"""
검색 계획 및 검색 실행 계층.

담당 역할:
- 질문 해석 결과를 검색 계획으로 변환
- 검색 및 리랭크 전략 실행
- 검색 전용 질의 확장 로직을 한 곳에 유지

하지 않는 일:
- 도메인 또는 scope 판정
- 최종 답변 문구 생성
"""

from __future__ import annotations

import pickle
import re
from pathlib import Path
from typing import Any

import torch
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.vectorstores import FAISS
from sentence_transformers import CrossEncoder

from app.ai.sool_pipeline_v2.indexing import GmsEmbeddings
from app.ai.sool_pipeline_v2.models import (
    QueryType,
    QuestionAnalysis,
    RetrievalPlan,
    SoolDomain,
)
from app.core.config import settings


# --------------------
# 질의 분석기
# --------------------


class QueryAnalyzer:
    """질문에서 재료 제약과 메타 특징을 추출해 검색어를 보강함."""

    CATEGORY_ALLOWLIST_BY_QUERY_TYPE = {
        QueryType.RECOMMEND: {"difficulty", "speed", "taste", "ingredient_feature", "aroma", "season"},
        QueryType.INGREDIENT_SEARCH: {"ingredient_feature", "taste", "aroma", "season"},
        QueryType.PROCEDURE_DETAIL: {"difficulty", "manufacturing_method", "nuruk_type", "nuruk_detail", "processing", "speed", "steps", "actions"},
        QueryType.ATTRIBUTE_DETAIL: {"taste", "aroma", "season"},
        QueryType.COMPARE: {"difficulty", "speed", "taste", "aroma", "season", "manufacturing_method"},
    }

    NEGATION_PATTERNS = [
        r"(?P<ingredient>[가-힣A-Za-z0-9·\s,와과이랑]+)\s*(?:없이|제외|빼고|말고|제외하고|건너뛰고)",
        r"(?P<ingredient>[가-힣A-Za-z0-9·\s,와과이랑]+)(?:이|가)?\s*(?:안\s*들어|안들어|들어가지\s*않|들어있지\s*않)",
        r"(?P<ingredient>[가-힣A-Za-z0-9·\s,와과이랑]+)(?:을|를)?\s*(?:안\s*넣|안넣|넣지\s*않|사용하지\s*않|쓰지\s*않)",
    ]

    def __init__(self, all_ingredients: list[str], mapping_data: dict[str, Any] | None = None):
        self.all_ingredients = sorted(set(ingredient for ingredient in all_ingredients if ingredient), key=len, reverse=True)
        self.mapping_data = mapping_data or {}
        self.optimized_mappings = self._optimize_mappings()

    def analyze(self, query: str, query_type: str) -> dict[str, Any]:
        negative_ingredients = self._extract_negative(query)
        positive_ingredients = self._extract_positive(query, exclude=negative_ingredients)
        meta_result = self._extract_meta_features(query, query_type)

        return {
            "positive": positive_ingredients,
            "negative": negative_ingredients,
            "features": meta_result["keys"],
            "expanded_terms": meta_result["terms"],
            "full_analysis_query": f"{query} {meta_result['terms']}".strip(),
        }

    def _optimize_mappings(self) -> list[dict[str, Any]]:
        optimized: list[dict[str, Any]] = []
        for category, mappings in self.mapping_data.items():
            if not isinstance(mappings, dict):
                continue
            for canonical_key, keywords in mappings.items():
                all_synonyms: list[str] = []
                if isinstance(keywords, list):
                    all_synonyms = keywords
                elif isinstance(keywords, dict):
                    for nested_values in keywords.values():
                        if isinstance(nested_values, list):
                            all_synonyms.extend(nested_values)
                unique_synonyms = sorted(set(all_synonyms), key=len, reverse=True)
                if not unique_synonyms:
                    continue
                optimized.append(
                    {
                        "category": category,
                        "canonical_key": canonical_key,
                        "sorted_synonyms": unique_synonyms,
                        "all_synonyms": list(unique_synonyms),
                    }
                )
        return optimized

    def _extract_meta_features(self, query: str, query_type: str) -> dict[str, Any]:
        found_keys: list[str] = []
        expansion_terms: list[str] = []
        allowed_categories = self.CATEGORY_ALLOWLIST_BY_QUERY_TYPE.get(query_type)
        if not allowed_categories:
            return {"keys": [], "terms": ""}

        for item in self.optimized_mappings:
            if item["category"] not in allowed_categories:
                continue
            if self._matches_any_synonym(query, item["sorted_synonyms"]):
                if item["canonical_key"] not in found_keys:
                    found_keys.append(item["canonical_key"])
                for synonym in item["all_synonyms"]:
                    if synonym not in expansion_terms:
                        expansion_terms.append(synonym)

        return {
            "keys": found_keys,
            "terms": " ".join(expansion_terms),
        }

    def _extract_negative(self, query: str) -> list[str]:
        found = set()
        for pattern in self.NEGATION_PATTERNS:
            for match in re.finditer(pattern, query):
                raw_ingredient = match.group("ingredient")
                parts = [part.strip() for part in re.split(r"[,/\s]|와|과|이랑|및", raw_ingredient) if part.strip()]
                for part in parts:
                    for ingredient in self.all_ingredients:
                        if ingredient in part and ingredient.strip():
                            found.add(ingredient)
        return list(found)

    def _extract_positive(self, query: str, exclude: list[str] | None = None) -> list[str]:
        exclude = exclude or []
        found: list[str] = []
        query_no_space = query.replace(" ", "")

        for ingredient in self.all_ingredients:
            if not ingredient or ingredient in exclude:
                continue

            ingredient_no_space = ingredient.replace(" ", "")
            if len(ingredient_no_space) == 1:
                if re.search(rf"{re.escape(ingredient)}(?:[은는이가을를도만로와과랑들넣첨섞빚띄술]|$|\s)", query):
                    found.append(ingredient)
            elif ingredient_no_space in query_no_space:
                found.append(ingredient)

        filtered = []
        for value in found:
            if not any(value != other and value in other for other in found):
                filtered.append(value)
        return filtered

    @staticmethod
    def _matches_any_synonym(query: str, synonyms: list[str]) -> bool:
        for synonym in synonyms:
            normalized = synonym.strip()
            if not normalized:
                continue
            if len(normalized.replace(" ", "")) <= 1:
                pattern = rf"(?<![가-힣A-Za-z0-9]){re.escape(normalized)}(?![가-힣A-Za-z0-9])"
                if re.search(pattern, query):
                    return True
                continue
            if normalized in query:
                return True
        return False


# --------------------
# 검색 계획 빌더
# --------------------


def build_retrieval_plan(analysis: QuestionAnalysis) -> RetrievalPlan:
    query_type = analysis.query_type
    category_filters = list(analysis.constraints.include_ingredient_categories)
    if "약재" in analysis.constraints.meta_features and "약재" not in category_filters:
        category_filters.append("약재")
    if query_type == QueryType.SIMPLE_LOOKUP:
        candidate_strategy = "exact"
        rerank_strategy = "skip"
    elif analysis.entities.sources and analysis.entities.recipe_ids and query_type == QueryType.RECOMMEND:
        candidate_strategy = "scoped_results_recommend"
        rerank_strategy = "small"
    elif analysis.entities.sources and analysis.entities.recipe_ids and query_type == QueryType.INGREDIENT_SEARCH:
        candidate_strategy = "scoped_results_constrained"
        rerank_strategy = "small"
    elif query_type == QueryType.COMPARE and len(analysis.entities.recipe_ids) == 2:
        candidate_strategy = "scoped_compare_context"
        rerank_strategy = "small"
    elif analysis.scope == "COMPARE_CONTEXT" and query_type == QueryType.COMPARE:
        candidate_strategy = "scoped_compare_context"
        rerank_strategy = "small"
    elif analysis.scope == "LAST_RESULTS" and query_type == QueryType.COMPARE:
        candidate_strategy = "scoped_results_compare"
        rerank_strategy = "small"
    elif analysis.scope == "LAST_RESULTS" and query_type == QueryType.RECOMMEND:
        candidate_strategy = "scoped_results_recommend"
        rerank_strategy = "small"
    elif analysis.scope == "LAST_RESULTS" and query_type == QueryType.INGREDIENT_SEARCH:
        candidate_strategy = "scoped_results_constrained"
        rerank_strategy = "small"
    elif analysis.scope == "LAST_RESULTS" and query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL]:
        candidate_strategy = "scoped_results_detail"
        rerank_strategy = "small"
    elif analysis.scope in ["CURRENT_RECIPE", "EXPLICIT_RECIPE"] and query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL]:
        candidate_strategy = "scoped_detail"
        rerank_strategy = "small"
    elif query_type == QueryType.INGREDIENT_SEARCH:
        candidate_strategy = "constrained"
        rerank_strategy = "small"
    elif query_type == QueryType.COMPARE:
        candidate_strategy = "compare"
        rerank_strategy = "small"
    else:
        candidate_strategy = "broad"
        rerank_strategy = "default"

    return RetrievalPlan(
        domain=analysis.domain,
        query_type=query_type,
        search_query=analysis.search_query or analysis.normalized_query or "",
        target_recipe_ids=list(analysis.entities.recipe_ids),
        include_ingredients=list(analysis.constraints.include_ingredients),
        exclude_ingredients=list(analysis.constraints.exclude_ingredients),
        include_ingredient_categories=category_filters,
        compare_target_ids=list(analysis.entities.recipe_ids[:2]),
        attribute_keys=list(analysis.constraints.attribute_keys),
        candidate_strategy=candidate_strategy,
        rerank_strategy=rerank_strategy,
    )


# --------------------
# 검색 실행기
# --------------------


class RetrievalService:
    """분석 결과를 바탕으로 검색과 리랭크를 실행함."""

    def __init__(
        self,
        recipes: list[dict[str, Any]],
        ingredients: list[str] | None = None,
        mapping_data: dict[str, Any] | None = None,
        ingredient_category_map: dict[str, str] | None = None,
        faiss_index_dir: Path | None = None,
        faiss_index_name: str | None = None,
        bm25_pkl_path: Path | None = None,
        domain: str = SoolDomain.TRADITIONAL,
    ):
        self.domain = domain
        embeddings = GmsEmbeddings()
        faiss_index_dir, faiss_index_name = self._resolve_faiss_load_args(faiss_index_dir, faiss_index_name, domain)
        self.vectorstore = FAISS.load_local(
            faiss_index_dir,
            embeddings,
            index_name=faiss_index_name,
            allow_dangerous_deserialization=True,
        )
        self.faiss_retriever = self.vectorstore.as_retriever(search_kwargs={"k": settings.FAISS_K})

        self.bm25_pkl_path = bm25_pkl_path or self._resolve_bm25_path(domain)
        with open(self.bm25_pkl_path, "rb") as file_obj:
            self.bm25 = pickle.load(file_obj)
        self.bm25.k = settings.BM25_K
        self.retriever_cache: dict[tuple[str, float, float], EnsembleRetriever] = {}

        device = settings.RERANKER_DEVICE
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.reranker = CrossEncoder(settings.RERANKER_MODEL, device=device)

        self.recipe_map = {str(item["recipe_id"]): item for item in recipes if item.get("recipe_id")}
        ingredient_set = set(ingredients or [])
        for item in recipes:
            for ingredient in item.get("search_meta", {}).get("ingredients_flat", []):
                if ingredient:
                    ingredient_set.add(ingredient)

        self.all_ingredients = sorted(ingredient_set, key=len, reverse=True)
        self.query_analyzer = QueryAnalyzer(self.all_ingredients, mapping_data=mapping_data)
        self.ingredient_category_map = ingredient_category_map or {}
        self._ingredients_by_recipe_id = {
            recipe_id: item.get("search_meta", {}).get("ingredients_flat", [])
            for recipe_id, item in self.recipe_map.items()
        }
        self._ingredient_categories_by_recipe_id = {
            recipe_id: self._categories_for_ingredients(item.get("search_meta", {}).get("ingredients_flat", []))
            for recipe_id, item in self.recipe_map.items()
        }
        self._docs_by_recipe_id: dict[str, list] = {}
        try:
            for doc in self.vectorstore.docstore._dict.values():
                recipe_id = doc.metadata.get("recipe_id")
                if recipe_id:
                    self._docs_by_recipe_id.setdefault(str(recipe_id), []).append(doc)
        except Exception:
            pass

    def retrieve(self, analysis: QuestionAnalysis, plan: RetrievalPlan) -> tuple[str, list]:
        analyzed = self.query_analyzer.analyze(plan.search_query, plan.query_type)
        search_query = self._build_search_query(plan.search_query, analyzed)
        forbidden_ids = self._build_forbidden_recipe_ids(plan.exclude_ingredients or analyzed["negative"])
        keyword_boosts = plan.include_ingredients or analyzed["positive"]
        category_filters = plan.include_ingredient_categories

        ingredient_seed_docs = self._ingredient_seed_candidates(keyword_boosts, category_filters)

        if plan.candidate_strategy in ["scoped_results_recommend", "scoped_results_constrained", "scoped_results_compare", "scoped_results_detail", "scoped_compare_context", "scoped_detail"]:
            initial_docs = self._scoped_result_candidates(plan.target_recipe_ids)
            initial_docs = self._apply_negative_filter(initial_docs, forbidden_ids)
            if plan.candidate_strategy == "scoped_results_constrained":
                initial_docs = self._apply_positive_filter(initial_docs, keyword_boosts, category_filters, strict=True)
            initial_docs = self._unique_by_content(initial_docs)
            if not initial_docs:
                return search_query, []

            candidate_count = self._rerank_candidate_k(plan, bool(forbidden_ids))
            candidates = initial_docs[:candidate_count]
            ranked = self._rerank_candidates(search_query, candidates, keyword_boosts, bool(forbidden_ids))
            if not ranked and plan.query_type == QueryType.RECOMMEND:
                ranked = self._dedupe_docs(candidates, plan.query_type)
            ranked = self._dedupe_docs(ranked, plan.query_type)
            return search_query, ranked[:self._final_k(plan.query_type)]

        retriever = self._get_dynamic_retriever(plan)
        self._set_retriever_k(retriever, self._search_k(plan, bool(forbidden_ids)))
        initial_docs = retriever.invoke(search_query) or []

        if plan.target_recipe_ids:
            initial_docs = self._inject_exact_matches(initial_docs, plan.target_recipe_ids)
        if plan.candidate_strategy == "compare" and plan.compare_target_ids:
            initial_docs = self._inject_exact_matches(initial_docs, plan.compare_target_ids)

        initial_docs = self._apply_negative_filter(initial_docs, forbidden_ids)

        if plan.query_type == QueryType.INGREDIENT_SEARCH and keyword_boosts:
            try:
                keyword_docs = self.bm25.invoke(" ".join(keyword_boosts))
                initial_docs = keyword_docs[:10] + initial_docs
            except Exception:
                pass
        if ingredient_seed_docs:
            initial_docs = ingredient_seed_docs + initial_docs

        initial_docs = self._unique_by_content(initial_docs)
        if plan.query_type == QueryType.INGREDIENT_SEARCH:
            initial_docs = self._apply_positive_filter(initial_docs, keyword_boosts, category_filters, strict=True)
        if not initial_docs:
            return search_query, []

        if plan.rerank_strategy == "skip":
            ranked = initial_docs
        else:
            candidate_count = self._rerank_candidate_k(plan, bool(forbidden_ids))
            candidates = initial_docs[:candidate_count]
            ranked = self._rerank_candidates(search_query, candidates, keyword_boosts, bool(forbidden_ids))
            if not ranked and plan.query_type == QueryType.RECOMMEND:
                ranked = self._dedupe_docs(candidates, plan.query_type)

        ranked = self._dedupe_docs(ranked, plan.query_type)
        return search_query, ranked[:self._final_k(plan.query_type)]

    def docs_to_payload(self, docs: list) -> list[dict[str, Any]]:
        payload = []
        for doc in docs:
            metadata = dict(getattr(doc, "metadata", {}))
            payload.append(
                {
                    "title": metadata.get("title"),
                    "source": metadata.get("source"),
                    "recipe_id": metadata.get("recipe_id"),
                    "rerank_score": metadata.get("rerank_score"),
                    "content_preview": getattr(doc, "page_content", "")[:300],
                    "metadata": metadata,
                }
            )
        return payload

    def get_docs_by_recipe_ids(self, recipe_ids: list[str] | None) -> list:
        if not recipe_ids:
            return []
        docs: list = []
        for recipe_id in recipe_ids:
            docs.extend(self._docs_by_recipe_id.get(str(recipe_id), []))
        return self._unique_by_content(docs)

    def find_docs_by_title_phrases(self, phrases: list[str] | None, limit: int = 8) -> list:
        if not phrases:
            return []
        normalized_phrases = [self._normalize_doc_match_text(phrase) for phrase in phrases if phrase]
        normalized_phrases = [phrase for phrase in normalized_phrases if phrase]
        if not normalized_phrases:
            return []

        scored: list[tuple[int, Any]] = []
        for docs in self._docs_by_recipe_id.values():
            if not docs:
                continue
            doc = docs[0]
            title = str(doc.metadata.get("title") or "")
            source = str(doc.metadata.get("source") or "")
            normalized_title = self._normalize_doc_match_text(title)
            normalized_source = self._normalize_doc_match_text(source)
            best_score = 0
            for phrase in normalized_phrases:
                if phrase in normalized_title or normalized_title in phrase:
                    best_score = max(best_score, min(len(phrase), len(normalized_title)))
                elif phrase in normalized_source or normalized_source in phrase:
                    best_score = max(best_score, min(len(phrase), len(normalized_source)))
            if best_score > 0:
                scored.append((best_score, doc))

        scored.sort(key=lambda item: item[0], reverse=True)
        return self._unique_by_content([doc for _, doc in scored[:limit]])

    @staticmethod
    def _resolve_faiss_load_args(
        faiss_index_dir: Path | None,
        faiss_index_name: str | None,
        domain: str,
    ) -> tuple[Path, str]:
        if faiss_index_dir and faiss_index_name:
            return faiss_index_dir, faiss_index_name
        if domain == SoolDomain.MODERN:
            return settings.modern_faiss_index_dir, settings.modern_faiss_index_name
        if settings.faiss_index_path:
            index_path = settings.faiss_index_path
            pkl_path = settings.faiss_index_pkl_path or index_path.with_suffix(".pkl")
            if pkl_path.parent != index_path.parent or pkl_path.stem != index_path.stem:
                raise ValueError("FAISS 인덱스 설정의 디렉터리와 stem이 일치해야 합니다.")
            return index_path.parent, index_path.stem
        return settings.faiss_index_dir, "index"

    @staticmethod
    def _resolve_bm25_path(domain: str) -> Path:
        return settings.modern_bm25_pkl_path if domain == SoolDomain.MODERN else settings.bm25_pkl_path

    def _build_search_query(self, search_query: str, analyzed: dict[str, Any]) -> str:
        cleaned = search_query
        if analyzed["negative"]:
            for ingredient in analyzed["negative"]:
                cleaned = cleaned.replace(ingredient, "")
            cleaned = re.sub(r"(없이|안 들어가는|안들어가는|안 들어간|안들어간|제외|빼고|말고|없는|않은|않는|넣지)", "", cleaned)
            cleaned = " ".join(cleaned.split()).strip() or search_query
        if analyzed["features"]:
            cleaned = f"{cleaned} {' '.join(analyzed['features'])}".strip()
        return cleaned

    def _build_forbidden_recipe_ids(self, excluded_ingredients: list[str]) -> set[str]:
        if not excluded_ingredients:
            return set()
        return {
            recipe_id
            for recipe_id, ingredients in self._ingredients_by_recipe_id.items()
            if any(excluded in ingredients for excluded in excluded_ingredients)
        }

    def _get_dynamic_retriever(self, plan: RetrievalPlan) -> EnsembleRetriever:
        bm25_weight, faiss_weight = self._weights_for_plan(plan)
        cache_key = (plan.query_type, bm25_weight, faiss_weight)
        if cache_key in self.retriever_cache:
            return self.retriever_cache[cache_key]

        retriever = EnsembleRetriever(
            retrievers=[self.bm25, self.faiss_retriever],
            weights=[bm25_weight, faiss_weight],
        )
        self.retriever_cache[cache_key] = retriever
        return retriever

    @staticmethod
    def _weights_for_plan(plan: RetrievalPlan) -> tuple[float, float]:
        if plan.candidate_strategy == "compare":
            return 0.3, 0.7
        if plan.candidate_strategy == "exact":
            return 0.8, 0.2
        if plan.candidate_strategy == "constrained":
            return 0.7, 0.3
        if plan.candidate_strategy in ["scoped_results_recommend", "scoped_results_constrained", "scoped_results_compare", "scoped_results_detail", "scoped_compare_context", "scoped_detail"]:
            return 0.0, 1.0
        return settings.BM25_WEIGHT, settings.FAISS_WEIGHT

    @staticmethod
    def _set_retriever_k(retriever: EnsembleRetriever, search_k: int) -> None:
        for child in retriever.retrievers:
            if hasattr(child, "k"):
                child.k = search_k
            if hasattr(child, "search_kwargs"):
                child.search_kwargs["k"] = search_k

    @staticmethod
    def _search_k(plan: RetrievalPlan, has_negative_filter: bool) -> int:
        if has_negative_filter:
            return 100
        if plan.candidate_strategy == "exact":
            return 8
        if plan.candidate_strategy in ["scoped_detail", "compare", "scoped_results_recommend", "scoped_results_constrained", "scoped_results_compare", "scoped_results_detail", "scoped_compare_context"]:
            return max(12, settings.RERANK_CANDIDATE_K)
        return settings.FAISS_K

    @staticmethod
    def _rerank_candidate_k(plan: RetrievalPlan, has_negative_filter: bool) -> int:
        if has_negative_filter:
            return 20
        if plan.rerank_strategy == "small":
            return max(8, settings.RERANK_CANDIDATE_K)
        return max(12, settings.RERANK_CANDIDATE_K)

    def _rerank_candidates(
        self,
        search_query: str,
        candidates: list,
        keyword_boosts: list[str],
        has_negative_filter: bool,
    ) -> list:
        pairs = [[search_query, self._compact_doc_text(doc)] for doc in candidates]
        scores = self.reranker.predict(pairs)

        for index, doc in enumerate(candidates):
            score = float(scores[index])
            if keyword_boosts and self._doc_has_any_keyword(doc, keyword_boosts):
                score += 50.0
            doc.metadata["rerank_score"] = score

        ranked = sorted(candidates, key=lambda doc: doc.metadata.get("rerank_score", -10.0), reverse=True)
        threshold = -5.0 if has_negative_filter else 0.01
        return [doc for doc in ranked if doc.metadata.get("rerank_score", -10.0) >= threshold]

    def _inject_exact_matches(self, initial_docs: list, recipe_ids: list[str] | None) -> list:
        if not recipe_ids:
            return initial_docs
        injected = []
        for recipe_id in recipe_ids:
            injected.extend(self._docs_by_recipe_id.get(str(recipe_id), []))
        return injected[:10] + initial_docs if injected else initial_docs

    def _scoped_result_candidates(self, recipe_ids: list[str] | None) -> list:
        if not recipe_ids:
            return []
        scoped_docs = []
        for recipe_id in recipe_ids:
            scoped_docs.extend(self._docs_by_recipe_id.get(str(recipe_id), []))
        return scoped_docs

    def _ingredient_seed_candidates(self, required_keywords: list[str], required_categories: list[str] | None = None) -> list:
        required_categories = required_categories or []
        if not required_keywords and not required_categories:
            return []

        recipe_ids: list[str] = []
        for recipe_id, ingredients in self._ingredients_by_recipe_id.items():
            categories = self._ingredient_categories_by_recipe_id.get(recipe_id, set())
            matched_keyword = any(keyword in ingredients for keyword in required_keywords)
            matched_category = any(category in categories for category in required_categories)
            if matched_keyword or matched_category:
                recipe_ids.append(recipe_id)
        return self._scoped_result_candidates(recipe_ids)

    @staticmethod
    def _apply_negative_filter(docs: list, forbidden_ids: set[str]) -> list:
        if not forbidden_ids:
            return docs
        return [doc for doc in docs if str(doc.metadata.get("recipe_id")) not in forbidden_ids]

    def _apply_positive_filter(
        self,
        docs: list,
        required_keywords: list[str],
        required_categories: list[str] | None = None,
        strict: bool = False,
    ) -> list:
        required_categories = required_categories or []
        if not required_keywords and not required_categories:
            return docs
        filtered = [
            doc for doc in docs
            if self._doc_has_any_keyword(doc, required_keywords, required_categories)
        ]
        if strict:
            return filtered
        return filtered or docs

    @staticmethod
    def _normalize_doc_match_text(value: str) -> str:
        normalized = re.sub(r"\(.*?\)", "", value or "")
        for token in ("농업회사법인", "유한회사", "주식회사", "합자회사", "영농조합법인", "사단법인", "재단법인"):
            normalized = normalized.replace(token, " ")
        normalized = normalized.replace("㈜", " ").replace("(주)", " ").replace("주)", " ")
        normalized = re.sub(r"[^0-9A-Za-z가-힣]+", "", normalized)
        return normalized.lower()

    def _doc_has_any_keyword(self, doc, keyword_boosts: list[str], category_filters: list[str] | None = None) -> bool:
        recipe_id = str(doc.metadata.get("recipe_id"))
        ingredients = self._ingredients_by_recipe_id.get(recipe_id, [])
        categories = self._ingredient_categories_by_recipe_id.get(recipe_id, set())
        if category_filters and any(category in categories for category in category_filters):
            return True
        return any(keyword in ingredients for keyword in keyword_boosts)

    @staticmethod
    def _ingredient_category(name: str) -> str | None:
        lowered = str(name or "").lower()
        if any(token in lowered for token in ["과즙", "과실", "포도", "딸기", "복숭아", "사과", "배", "감귤", "유자", "머루", "오미자", "살구", "매실", "과일"]):
            return "과일"
        if any(token in lowered for token in ["꿀", "설탕", "물엿", "올리고당", "과당", "감미료"]):
            return "감미료"
        if any(token in lowered for token in ["누룩", "입국", "종국", "효모", "곡자", "백국", "국"]):
            return "발효제"
        if any(token in lowered for token in ["쌀", "찹쌀", "멥쌀", "보리", "밀", "옥수수", "율무", "곡물"]):
            return "곡물"
        if any(token in lowered for token in ["정제수", "물", "주정", "증류주", "원액"]):
            return "액체"
        if any(token in lowered for token in ["인삼", "지황", "생지황", "감초", "오가피", "강황", "약재"]):
            return "약재"
        return None

    def _categories_for_ingredients(self, ingredients: list[str]) -> set[str]:
        categories: set[str] = set()
        for ingredient in ingredients or []:
            category = self.ingredient_category_map.get(ingredient) or self._ingredient_category(ingredient)
            if category:
                categories.add(category)
        return categories

    @staticmethod
    def _unique_by_content(docs: list) -> list:
        unique = []
        seen_contents = set()
        for doc in docs:
            if doc.page_content not in seen_contents:
                unique.append(doc)
                seen_contents.add(doc.page_content)
        return unique

    def _dedupe_docs(self, docs: list, query_type: str) -> list:
        result = []
        seen_keys = set()
        recipe_count: dict[str, int] = {}
        title_count: dict[str, int] = {}
        dropped_count_by_title: dict[str, int] = {}

        max_per_recipe = {
            QueryType.ATTRIBUTE_DETAIL: 2,
            QueryType.PROCEDURE_DETAIL: 2,
            QueryType.COMPARE: 1,
            QueryType.RECOMMEND: 1,
            QueryType.INGREDIENT_SEARCH: 1,
            QueryType.UNKNOWN: 1,
        }.get(query_type, 1)
        max_per_title = {
            QueryType.ATTRIBUTE_DETAIL: 3,
            QueryType.PROCEDURE_DETAIL: 3,
            QueryType.COMPARE: 2,
            QueryType.RECOMMEND: 1,
            QueryType.INGREDIENT_SEARCH: 1,
            QueryType.UNKNOWN: 2,
        }.get(query_type, 1)

        for doc in docs:
            recipe_id = str(doc.metadata.get("recipe_id"))
            title = doc.metadata.get("title", "")
            content_key = doc.page_content[:100]
            key = (recipe_id, content_key)

            if key in seen_keys:
                if title:
                    dropped_count_by_title[title] = dropped_count_by_title.get(title, 0) + 1
                continue

            current_recipe_count = recipe_count.get(recipe_id, 0)
            current_title_count = title_count.get(title, 0)
            if recipe_id and current_recipe_count >= max_per_recipe:
                if title:
                    dropped_count_by_title[title] = dropped_count_by_title.get(title, 0) + 1
                continue
            if title and current_title_count >= max_per_title:
                dropped_count_by_title[title] = dropped_count_by_title.get(title, 0) + 1
                continue

            seen_keys.add(key)
            if recipe_id:
                recipe_count[recipe_id] = current_recipe_count + 1
            if title:
                title_count[title] = current_title_count + 1
            result.append(doc)

        marked_titles = set()
        for doc in result:
            title = doc.metadata.get("title", "")
            if title and title in dropped_count_by_title and title not in marked_titles:
                doc.metadata["dropped_duplicates"] = dropped_count_by_title[title]
                marked_titles.add(title)

        return result

    @staticmethod
    def _final_k(query_type: str) -> int:
        return {
            QueryType.ATTRIBUTE_DETAIL: 3,
            QueryType.PROCEDURE_DETAIL: 3,
            QueryType.COMPARE: 4,
            QueryType.RECOMMEND: 4,
            QueryType.INGREDIENT_SEARCH: 4,
            QueryType.UNKNOWN: 3,
        }.get(query_type, settings.FINAL_TOP_K)

    @staticmethod
    def _compact_doc_text(doc) -> str:
        title = doc.metadata.get("title", "")
        source = doc.metadata.get("source", "")
        content = doc.page_content[:700]
        return f"title: {title}\nsource: {source}\n{content}"

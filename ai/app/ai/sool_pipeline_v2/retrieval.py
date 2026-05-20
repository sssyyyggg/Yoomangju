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

import json
import pickle
import re
import time
from pathlib import Path
from typing import Any

import torch
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.vectorstores import FAISS
from openai import OpenAI, OpenAIError
from sentence_transformers import CrossEncoder

from app.ai.sool_pipeline_v2.indexing import GmsEmbeddings
from app.ai.sool_pipeline_v2.models import (
    QueryType,
    QuestionAnalysis,
    RetrievalPlan,
    SoolDomain,
)
from app.core.config import settings


client = OpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL,
)


# --------------------
# 질의 분석기
# --------------------


class QueryAnalyzer:
    INGREDIENT_STOPWORDS = {"술", "주류", "추천", "술추천", "추천술"}

    """질문에서 재료 제약과 메타 특징을 추출해 검색어를 보강함."""

    CATEGORY_ALLOWLIST_BY_QUERY_TYPE = {
        QueryType.RECOMMEND: {"difficulty", "speed", "taste", "ingredient_feature", "aroma", "season"},
        QueryType.INGREDIENT_SEARCH: {"ingredient_feature", "taste", "aroma", "season"},
        QueryType.PROCEDURE_DETAIL: {"difficulty", "manufacturing_method", "nuruk_type", "nuruk_detail", "processing", "speed", "steps", "actions"},
        QueryType.ATTRIBUTE_DETAIL: {"taste", "aroma", "season"},
        QueryType.COMPARE: {"difficulty", "speed", "taste", "aroma", "season", "manufacturing_method"},
    }

    NEGATION_PATTERNS = [
        r"(?P<ingredient>[가-힣A-Za-z0-9·\s,와과이랑]+)\s*(?:없이|없는|제외|빼고|말고|제외하고|건너뛰고)",
        r"(?P<ingredient>[가-힣A-Za-z0-9·\s,와과이랑]+)(?:이|가|은|는|을|를)?\s*(?:안\s*들어|안들어|안\s*들어가|안들어가|들어가지\s*않|들어있지\s*않|포함하지\s*않)",
        r"(?P<ingredient>[가-힣A-Za-z0-9·\s,와과이랑]+)(?:을|를)?\s*(?:안\s*넣|안넣|넣지\s*않|사용하지\s*않|쓰지\s*않)",
        r"(?P<ingredient>[가-힣A-Za-z0-9·\s,와과이랑]+)(?:이|가|은|는|을|를)?\s*(?:싫어|안\s*좋아|꺼려|피하)",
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
            "avoid_features": meta_result["avoid_keys"],
            "avoid_terms": meta_result["avoid_terms"],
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

    def _is_negative_feature(self, query: str, synonym: str) -> bool:
        patterns = [
            rf"{re.escape(synonym)}\s*(?:없이|없는|제외|제외하고|빼고|말고)",
            rf"{re.escape(synonym)}(?:이|가|은|는|을|를)?\s*(?:안\s*들어|안들어|안\s*들어가|안들어가|들어가지\s*않|들어있지\s*않|포함하지\s*않)",
            rf"{re.escape(synonym)}(?:을|를)?\s*(?:안\s*넣|안넣|넣지\s*않|사용하지\s*않|쓰지\s*않)",
            rf"{re.escape(synonym)}(?:이|가|은|는|을|를)?\s*(?:싫어|안\s*좋아|꺼려|피하)",
        ]
        return any(re.search(pattern, query) for pattern in patterns)

    @staticmethod
    def _match_synonym(query: str, synonym: str) -> bool:
        normalized = synonym.strip()
        if not normalized:
            return False
        if len(normalized.replace(" ", "")) <= 1:
            pattern = rf"(?<![가-힣A-Za-z0-9]){re.escape(normalized)}(?![가-힣A-Za-z0-9])"
            return re.search(pattern, query) is not None
        return normalized in query

    def _extract_meta_features(self, query: str, query_type: str) -> dict[str, Any]:
        found_keys: list[str] = []
        expansion_terms: list[str] = []
        avoid_keys: list[str] = []
        avoid_terms: list[str] = []

        allowed_categories = self.CATEGORY_ALLOWLIST_BY_QUERY_TYPE.get(query_type)
        if not allowed_categories:
            return {"keys": [], "terms": "", "avoid_keys": [], "avoid_terms": []}

        for item in self.optimized_mappings:
            if item["category"] not in allowed_categories:
                continue
            matched_syns = [syn for syn in item["sorted_synonyms"] if self._match_synonym(query, syn)]
            if not matched_syns:
                continue

            is_neg = False
            for syn in matched_syns:
                if self._is_negative_feature(query, syn):
                    is_neg = True
                    break

            if is_neg:
                if item["canonical_key"] not in avoid_keys:
                    avoid_keys.append(item["canonical_key"])
                for synonym in item["all_synonyms"]:
                    if synonym not in avoid_terms:
                        avoid_terms.append(synonym)
            else:
                if item["canonical_key"] not in found_keys:
                    found_keys.append(item["canonical_key"])
                for synonym in item["all_synonyms"]:
                    if synonym not in expansion_terms:
                        expansion_terms.append(synonym)

        return {
            "keys": found_keys,
            "terms": " ".join(expansion_terms),
            "avoid_keys": avoid_keys,
            "avoid_terms": avoid_terms,
        }

    def _extract_negative(self, query: str) -> list[str]:
        found = set()
        for pattern in self.NEGATION_PATTERNS:
            for match in re.finditer(pattern, query):
                raw_ingredient = match.group("ingredient")
                parts = [part.strip() for part in re.split(r"[,/\s]|와|과|이랑|및", raw_ingredient) if part.strip()]
                for part in parts:
                    for ingredient in self.all_ingredients:
                        if ingredient in part and ingredient.strip() and not self._is_ingredient_stopword(ingredient):
                            found.add(ingredient)
        return list(found)

    def _extract_positive(self, query: str, exclude: list[str] | None = None) -> list[str]:
        exclude = exclude or []
        found: list[str] = []
        query_no_space = query.replace(" ", "")

        for ingredient in self.all_ingredients:
            if not ingredient or ingredient in exclude or self._is_ingredient_stopword(ingredient):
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

    @classmethod
    def _is_ingredient_stopword(cls, value: str) -> bool:
        return str(value or "").strip() in cls.INGREDIENT_STOPWORDS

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


class ModernQueryPlanner:
    """Rewrite modern product requests into retrieval terms without choosing products."""

    CACHE_TTL_SECONDS = 60
    CACHE_MAX_SIZE = 512

    def __init__(self, mapping_data: dict[str, Any] | None = None):
        self.mapping_data = mapping_data or {}
        self.optimized_mappings = self._optimize_mappings()
        self.mapping_signature = self._mapping_signature(self.mapping_data)
        self._plan_cache: dict[str, tuple[float, dict[str, Any]]] = {}

    def plan(self, question: str) -> dict[str, Any]:
        cache_key = self._cache_key(question)
        cached = self._get_cached_plan(cache_key)
        if cached is not None:
            cached_plan = dict(cached)
            cached_plan["cache_hit"] = True
            return cached_plan

        fallback = self._fallback_plan(question)
        prompt = f"""
Return JSON only. Rewrite this Korean modern-liquor recommendation request for DB retrieval.

Do not choose products. Extract search terms that can be matched against product description,
ingredients, alcohol, pairing, taste, aroma, and special note fields.

JSON schema:
{{
  "target_food": string|null,
  "taste_terms": string[],
  "aroma_terms": string[],
  "pairing_terms": string[],
  "ingredient_terms": string[],
  "avoid_terms": string[],
  "rewrite_queries": string[]
}}

Question: {question}
""".strip()
        try:
            response = client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "You rewrite Korean alcohol search queries and return JSON only."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0,
            )
            payload = json.loads(response.choices[0].message.content or "{}")
        except (OpenAIError, json.JSONDecodeError, TypeError, ValueError):
            fallback["cache_hit"] = False
            fallback["fallback_used"] = True
            return fallback

        result = self._merge_plan(fallback, payload, question)
        result["cache_hit"] = False
        result["fallback_used"] = False
        self._set_cached_plan(cache_key, result)
        return result

    def _fallback_plan(self, question: str) -> dict[str, Any]:
        terms: list[str] = self._mapping_terms(question)
        if not terms:
            terms = [token for token in re.split(r"\s+", question) if token]
        terms = self._unique_terms(terms)
        return {
            "conditioned": self._has_specific_condition(question),
            "target_food": self._first_food(question),
            "taste_terms": [],
            "aroma_terms": [],
            "pairing_terms": terms,
            "ingredient_terms": [],
            "avoid_terms": [],
            "rewrite_queries": self._rewrite_queries(question, terms),
        }

    def _merge_plan(self, fallback: dict[str, Any], payload: dict[str, Any], question: str) -> dict[str, Any]:
        result = dict(fallback)
        for key in ["taste_terms", "aroma_terms", "pairing_terms", "ingredient_terms", "avoid_terms", "rewrite_queries"]:
            result[key] = self._unique_terms(list(payload.get(key) or []) + list(fallback.get(key) or []))
        target_food = payload.get("target_food") or fallback.get("target_food")
        result["target_food"] = str(target_food).strip() if target_food else None
        result["conditioned"] = bool(fallback.get("conditioned") or result["target_food"])
        result["rewrite_queries"] = self._unique_terms(result["rewrite_queries"] + self._rewrite_queries(question, self._all_positive_terms(result)))
        return result

    def _optimize_mappings(self) -> list[dict[str, Any]]:
        optimized: list[dict[str, Any]] = []
        allowed_categories = {"modern_pairing", "taste", "aroma", "ingredient_feature"}
        for category, mappings in self.mapping_data.items():
            if category not in allowed_categories or not isinstance(mappings, dict):
                continue
            for canonical_key, values in mappings.items():
                synonyms: list[str] = []
                if isinstance(values, list):
                    synonyms = values
                elif isinstance(values, dict):
                    for nested_values in values.values():
                        if isinstance(nested_values, list):
                            synonyms.extend(nested_values)
                synonyms = self._unique_terms([canonical_key, *synonyms])
                if synonyms:
                    optimized.append({"canonical_key": canonical_key, "synonyms": synonyms})
        return optimized

    def _mapping_terms(self, question: str) -> list[str]:
        terms: list[str] = []
        for item in self.optimized_mappings:
            if any(synonym and synonym in question for synonym in item["synonyms"]):
                terms.extend(item["synonyms"])
        return self._unique_terms(terms)

    def _cache_key(self, question: str) -> str:
        normalized = " ".join(str(question or "").split())
        return f"{settings.OPENAI_CHAT_MODEL}:{self.mapping_signature}:{normalized}"

    def _get_cached_plan(self, key: str) -> dict[str, Any] | None:
        item = self._plan_cache.get(key)
        if not item:
            return None
        expires_at, plan = item
        if expires_at < time.time():
            self._plan_cache.pop(key, None)
            return None
        return dict(plan)

    def _set_cached_plan(self, key: str, plan: dict[str, Any]) -> None:
        if len(self._plan_cache) >= self.CACHE_MAX_SIZE:
            oldest_key = next(iter(self._plan_cache))
            self._plan_cache.pop(oldest_key, None)
        cached_plan = dict(plan)
        cached_plan.pop("cache_hit", None)
        self._plan_cache[key] = (time.time() + self.CACHE_TTL_SECONDS, cached_plan)

    @staticmethod
    def _mapping_signature(mapping_data: dict[str, Any]) -> str:
        try:
            payload = json.dumps(mapping_data, ensure_ascii=False, sort_keys=True)
        except TypeError:
            payload = str(mapping_data)
        return str(abs(hash(payload)))

    def _all_positive_terms(self, plan: dict[str, Any]) -> list[str]:
        terms: list[str] = []
        for key in ["target_food", "taste_terms", "aroma_terms", "pairing_terms", "ingredient_terms"]:
            value = plan.get(key)
            if isinstance(value, str):
                terms.append(value)
            elif isinstance(value, list):
                terms.extend(value)
        return self._unique_terms(terms)

    def _rewrite_queries(self, question: str, terms: list[str]) -> list[str]:
        joined_terms = " ".join(self._unique_terms(terms)[:8])
        queries = [question]
        if joined_terms:
            queries.append(f"{question} {joined_terms}")
            queries.append(f"현대주 추천 {joined_terms}")
        return self._unique_terms(queries)

    @staticmethod
    def _first_food(question: str) -> str | None:
        match = re.search(r"([가-힣A-Za-z0-9]+)(?:랑|와|과|에)\s*잘?\s*어울", question)
        return match.group(1) if match else None

    @staticmethod
    def _has_specific_condition(question: str) -> bool:
        markers = [
            "어울", "페어링", "안주", "맛", "향", "달", "상큼", "산미", "도수",
            "낮", "높", "과일", "포도", "회", "고기", "치즈", "디저트", "탄산",
        ]
        return any(marker in question for marker in markers)

    @staticmethod
    def _unique_terms(values: list[Any]) -> list[str]:
        result: list[str] = []
        for value in values:
            text = str(value or "").strip()
            if not text or text in result:
                continue
            result.append(text)
        return result


def build_retrieval_plan(analysis: QuestionAnalysis) -> RetrievalPlan:
    query_type = analysis.query_type
    category_filters = list(analysis.constraints.include_ingredient_categories)
    if "약재" in analysis.constraints.meta_features and "약재" not in category_filters:
        category_filters.append("약재")
    if query_type == QueryType.SIMPLE_LOOKUP:
        candidate_strategy = "exact"
        rerank_strategy = "skip"
    elif analysis.domain == SoolDomain.MODERN and query_type == QueryType.RECOMMEND and not analysis.entities.titles:
        candidate_strategy = "broad"
        rerank_strategy = "default"
    elif analysis.domain == SoolDomain.MODERN and query_type == QueryType.INGREDIENT_SEARCH and not analysis.entities.titles:
        candidate_strategy = "constrained"
        rerank_strategy = "small"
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
        avoid_terms=[],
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
        self.modern_query_planner = ModernQueryPlanner(mapping_data=mapping_data)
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

    def retrieve(self, analysis: QuestionAnalysis, plan: RetrievalPlan) -> tuple[str, list, dict[str, Any]]:
        debug: dict[str, Any] = {
            "candidate_strategy": plan.candidate_strategy,
            "rerank_strategy": plan.rerank_strategy,
            "rewrite_query_count": 1,
            "initial_count": 0,
            "after_filter_count": 0,
            "rerank_candidate_count": 0,
            "ranked_count": 0,
            "final_count": 0,
            "match_level_counts": {},
            "modern_query_cache_hit": None,
            "modern_query_cache_ttl_seconds": self.modern_query_planner.CACHE_TTL_SECONDS,
            "modern_query_fallback_used": None,
            "forbidden_recipe_count": 0,
        }
        analyzed = self.query_analyzer.analyze(plan.search_query, plan.query_type)
        search_query = self._build_search_query(plan.search_query, analyzed, plan.exclude_ingredients)
        excluded_ingredients = plan.exclude_ingredients or analyzed["negative"]
        forbidden_ids = self._build_forbidden_recipe_ids(excluded_ingredients)
        debug["forbidden_recipe_count"] = len(forbidden_ids)
        keyword_boosts = plan.include_ingredients or analyzed["positive"]
        category_filters = plan.include_ingredient_categories
        avoid_terms = list(plan.avoid_terms or []) + list(analyzed.get("avoid_terms") or [])

        ingredient_seed_docs = self._ingredient_seed_candidates(keyword_boosts, category_filters)
        modern_plan = None

        if plan.candidate_strategy in ["scoped_results_recommend", "scoped_results_constrained", "scoped_results_compare", "scoped_results_detail", "scoped_compare_context", "scoped_detail"]:
            initial_docs = self._scoped_result_candidates(plan.target_recipe_ids)
            debug["initial_count"] = len(initial_docs)
            initial_docs = self._apply_negative_filter(initial_docs, forbidden_ids, excluded_ingredients)
            if plan.candidate_strategy == "scoped_results_constrained":
                initial_docs = self._apply_positive_filter(initial_docs, keyword_boosts, category_filters, strict=True)
            initial_docs = self._unique_by_content(initial_docs)
            debug["after_filter_count"] = len(initial_docs)
            if not initial_docs:
                return search_query, [], debug

            candidate_count = self._rerank_candidate_k(plan, bool(forbidden_ids))
            candidates = initial_docs[:candidate_count]
            debug["rerank_candidate_count"] = len(candidates)
            ranked = self._rerank_candidates(search_query, candidates, keyword_boosts, bool(forbidden_ids), avoid_terms=avoid_terms)
            if modern_plan is not None and not ranked:
                ranked = candidates
            if not ranked and plan.query_type == QueryType.RECOMMEND:
                ranked = self._dedupe_docs(candidates, plan.query_type)
            ranked = self._dedupe_docs(ranked, plan.query_type)
            ranked = self._apply_negative_filter(ranked, forbidden_ids, excluded_ingredients)
            final_docs = ranked[:self._final_k(plan.query_type)]
            debug["ranked_count"] = len(ranked)
            debug["final_count"] = len(final_docs)
            return search_query, final_docs, debug

        if self._should_use_modern_planner(plan):
            modern_plan = self.modern_query_planner.plan(plan.search_query)
            search_queries = modern_plan.get("rewrite_queries") or [search_query]
            debug["rewrite_query_count"] = len(search_queries[:4])
            debug["modern_query_cache_hit"] = bool(modern_plan.get("cache_hit"))
            debug["modern_query_fallback_used"] = bool(modern_plan.get("fallback_used"))
            search_query = " | ".join(search_queries[:4])
            initial_docs = self._retrieve_multi_query(plan, search_queries, bool(forbidden_ids))
        else:
            retriever = self._get_dynamic_retriever(plan)
            self._set_retriever_k(retriever, self._search_k(plan, bool(forbidden_ids)))
            initial_docs = retriever.invoke(search_query) or []
        debug["initial_count"] = len(initial_docs)

        if plan.target_recipe_ids:
            initial_docs = self._inject_exact_matches(initial_docs, plan.target_recipe_ids)
        if plan.candidate_strategy == "compare" and plan.compare_target_ids:
            initial_docs = self._inject_exact_matches(initial_docs, plan.compare_target_ids)

        initial_docs = self._apply_negative_filter(initial_docs, forbidden_ids, excluded_ingredients)

        if plan.query_type == QueryType.INGREDIENT_SEARCH and keyword_boosts:
            try:
                keyword_docs = self.bm25.invoke(" ".join(keyword_boosts))
                initial_docs = keyword_docs[:10] + initial_docs
            except Exception:
                pass
        if ingredient_seed_docs:
            initial_docs = ingredient_seed_docs + initial_docs

        initial_docs = self._apply_negative_filter(initial_docs, forbidden_ids, excluded_ingredients)
        initial_docs = self._unique_by_content(initial_docs)
        debug["after_filter_count"] = len(initial_docs)
        if modern_plan is not None:
            initial_docs = self._score_modern_candidates(initial_docs, modern_plan)
            debug["match_level_counts"] = self._match_level_counts(initial_docs)
        if plan.query_type == QueryType.INGREDIENT_SEARCH and modern_plan is None:
            initial_docs = self._apply_positive_filter(initial_docs, keyword_boosts, category_filters, strict=True)
            debug["after_filter_count"] = len(initial_docs)
        if not initial_docs:
            return search_query, [], debug

        if plan.rerank_strategy == "skip" or self._should_skip_rerank(plan, bool(forbidden_ids), modern_plan):
            ranked = initial_docs
        else:
            candidate_count = self._rerank_candidate_k(plan, bool(forbidden_ids))
            candidates = initial_docs[:candidate_count]
            debug["rerank_candidate_count"] = len(candidates)
            ranked = self._rerank_candidates(search_query, candidates, keyword_boosts, bool(forbidden_ids), avoid_terms=avoid_terms)
            if not ranked and plan.query_type == QueryType.RECOMMEND:
                ranked = self._dedupe_docs(candidates, plan.query_type)

        ranked = self._dedupe_docs(ranked, plan.query_type)
        if modern_plan is not None:
            ranked = self._rank_modern_candidates(ranked)
            ranked = self._apply_modern_precision_guard(ranked)
            debug["match_level_counts"] = self._match_level_counts(ranked)
        ranked = self._apply_negative_filter(ranked, forbidden_ids, excluded_ingredients)
        final_docs = ranked[:self._final_k(plan.query_type)]
        if avoid_terms:
            filtered_final = []
            for doc in final_docs:
                doc_text = self._compact_doc_text(doc).lower()
                if not any(term in doc_text for term in [t.lower() for t in avoid_terms]):
                    filtered_final.append(doc)
            final_docs = filtered_final
        debug["ranked_count"] = len(ranked)
        debug["final_count"] = len(final_docs)
        return search_query, final_docs, debug

    def _should_use_modern_planner(self, plan: RetrievalPlan) -> bool:
        if self.domain != SoolDomain.MODERN:
            return False
        if plan.query_type not in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
            return False
        return plan.candidate_strategy in ["broad", "constrained"]

    def _should_skip_rerank(
        self,
        plan: RetrievalPlan,
        has_negative_filter: bool,
        modern_plan: dict[str, Any] | None,
    ) -> bool:
        if self.domain != SoolDomain.TRADITIONAL:
            return False
        if modern_plan is not None or has_negative_filter:
            return False
        return plan.query_type == QueryType.RECOMMEND and plan.candidate_strategy == "broad"

    def _retrieve_multi_query(self, plan: RetrievalPlan, search_queries: list[str], has_negative_filter: bool) -> list:
        retriever = self._get_dynamic_retriever(plan)
        self._set_retriever_k(retriever, max(self._search_k(plan, has_negative_filter), settings.FAISS_K))
        docs: list = []
        for query in search_queries[:4]:
            query = str(query or "").strip()
            if not query:
                continue
            try:
                docs.extend(retriever.invoke(query) or [])
            except Exception:
                continue
        return docs

    def _score_modern_candidates(self, docs: list, modern_plan: dict[str, Any]) -> list:
        direct_terms = self._modern_terms([modern_plan.get("target_food")])
        positive_terms = self._modern_terms(
            direct_terms
            + list(modern_plan.get("taste_terms") or [])
            + list(modern_plan.get("aroma_terms") or [])
            + list(modern_plan.get("pairing_terms") or [])
            + list(modern_plan.get("ingredient_terms") or [])
        )
        avoid_terms = self._modern_terms(list(modern_plan.get("avoid_terms") or []))
        conditioned = bool(modern_plan.get("conditioned"))

        for doc in docs:
            haystack = self._modern_doc_text(doc)
            direct_matches = [term for term in direct_terms if term in haystack]
            positive_matches = [term for term in positive_terms if term in haystack]
            avoid_matches = [term for term in avoid_terms if term in haystack]

            score = len(set(positive_matches)) * 2.0 + len(set(direct_matches)) * 4.0
            score -= len(set(avoid_matches)) * 3.0
            rerank_score = float(getattr(doc, "metadata", {}).get("rerank_score") or 0.0)
            score += min(max(rerank_score, -1.0), 3.0)

            if not conditioned:
                match_level = None
            elif direct_terms and direct_matches:
                match_level = "direct"
            elif positive_matches:
                match_level = "similar"
            else:
                match_level = "weak"

            doc.metadata["modern_query_plan"] = modern_plan
            doc.metadata["modern_relevance_score"] = round(score, 4)
            doc.metadata["match_level"] = match_level
            doc.metadata["matched_terms"] = sorted(set(direct_matches + positive_matches))
            doc.metadata["match_reason"] = self._modern_match_reason(match_level, direct_terms, doc.metadata["matched_terms"]) if match_level else None

        return docs

    @staticmethod
    def _rank_modern_candidates(docs: list) -> list:
        return sorted(
            docs,
            key=lambda doc: (
                {"direct": 2, "similar": 1, "weak": 0}.get(doc.metadata.get("match_level"), 0),
                doc.metadata.get("modern_relevance_score", -999.0),
                doc.metadata.get("rerank_score", -999.0),
            ),
            reverse=True,
        )

    @staticmethod
    def _apply_modern_precision_guard(docs: list) -> list:
        if not docs:
            return docs
        levels = [doc.metadata.get("match_level") for doc in docs if doc.metadata.get("match_level")]
        if levels and all(level == "weak" for level in levels):
            return docs[:2]
        return docs

    @staticmethod
    def _match_level_counts(docs: list) -> dict[str, int]:
        counts: dict[str, int] = {}
        for doc in docs:
            level = (getattr(doc, "metadata", {}) or {}).get("match_level") or "none"
            counts[level] = counts.get(level, 0) + 1
        return counts

    @staticmethod
    def _modern_terms(values: list[Any]) -> list[str]:
        result: list[str] = []
        for value in values:
            text = str(value or "").strip().lower()
            if not text:
                continue
            parts = [text] if " " not in text else [text, *text.split()]
            for part in parts:
                part = part.strip()
                if len(part) < 2 or part in result:
                    continue
                result.append(part)
        return result

    @staticmethod
    def _modern_doc_text(doc) -> str:
        metadata = getattr(doc, "metadata", {}) or {}
        values = [
            getattr(doc, "page_content", "") or "",
            metadata.get("title", ""),
            metadata.get("source", ""),
            metadata.get("ingredients", ""),
            metadata.get("alcohol", ""),
        ]
        return " ".join(str(value or "").lower() for value in values)

    @staticmethod
    def _modern_match_reason(match_level: str, direct_terms: list[str], matched_terms: list[str]) -> str:
        if match_level == "direct":
            return f"DB 원문에서 핵심 조건({', '.join(direct_terms)})이 확인됩니다."
        if match_level == "similar":
            return f"직접 조건 매칭은 약하지만 유사 조건({', '.join(matched_terms[:5])})이 확인됩니다."
        return "질문 조건과 직접 맞는 DB 근거가 약해 유사 후보로만 볼 수 있습니다."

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

    def _build_search_query(
        self,
        search_query: str,
        analyzed: dict[str, Any],
        excluded_ingredients: list[str] | None = None,
    ) -> str:
        cleaned = search_query
        negative_terms = excluded_ingredients or analyzed["negative"]
        if negative_terms:
            for ingredient in negative_terms:
                cleaned = cleaned.replace(ingredient, "")
            cleaned = re.sub(r"(없이|안 들어가는|안들어가는|안 들어가|안들어가|안 들어간|안들어간|제외하고|제외|빼고|말고|없는|않은|않는|넣지|사용하지|포함하지)", "", cleaned)
            cleaned = " ".join(cleaned.split()).strip() or search_query
        if analyzed["features"]:
            cleaned = f"{cleaned} {' '.join(analyzed['features'])}".strip()
        return cleaned

    def _build_forbidden_recipe_ids(self, excluded_ingredients: list[str]) -> set[str]:
        if not excluded_ingredients:
            return set()
        forbidden_ids: set[str] = set()
        for recipe_id, ingredients in self._ingredients_by_recipe_id.items():
            if any(excluded in ingredients for excluded in excluded_ingredients):
                forbidden_ids.add(recipe_id)
                continue
            recipe = self.recipe_map.get(recipe_id, {})
            if self._text_has_any_term(self._recipe_match_text(recipe), excluded_ingredients):
                forbidden_ids.add(recipe_id)

        for recipe_id, docs in self._docs_by_recipe_id.items():
            if recipe_id in forbidden_ids:
                continue
            if any(self._text_has_any_term(self._doc_match_text(doc), excluded_ingredients) for doc in docs):
                forbidden_ids.add(recipe_id)
        return forbidden_ids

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
            return max(8, settings.RERANK_CANDIDATE_K)
        return settings.FAISS_K

    @staticmethod
    def _rerank_candidate_k(plan: RetrievalPlan, has_negative_filter: bool) -> int:
        if has_negative_filter:
            return 12
        if plan.rerank_strategy == "small":
            return min(8, settings.RERANK_CANDIDATE_K)
        return min(8, settings.RERANK_CANDIDATE_K)

    def _rerank_candidates(
        self,
        search_query: str,
        candidates: list,
        keyword_boosts: list[str],
        has_negative_filter: bool,
        avoid_terms: list[str] | None = None,
    ) -> list:
        pairs = [[search_query, self._compact_doc_text(doc)] for doc in candidates]
        scores = self.reranker.predict(pairs)
        avoid_terms_normalized = [str(t).strip().lower() for t in (avoid_terms or []) if t]

        for index, doc in enumerate(candidates):
            score = float(scores[index])
            if keyword_boosts and self._doc_has_any_keyword(doc, keyword_boosts):
                score += 50.0
            if avoid_terms_normalized:
                doc_text = self._compact_doc_text(doc).lower()
                if any(term in doc_text for term in avoid_terms_normalized):
                    score -= 100.0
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

    def _apply_negative_filter(
        self,
        docs: list,
        forbidden_ids: set[str],
        excluded_ingredients: list[str] | None = None,
    ) -> list:
        excluded_ingredients = excluded_ingredients or []
        if not forbidden_ids and not excluded_ingredients:
            return docs
        return [
            doc for doc in docs
            if str(doc.metadata.get("recipe_id")) not in forbidden_ids
            and not self._text_has_any_term(self._doc_match_text(doc), excluded_ingredients)
        ]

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
    def _text_has_any_term(text: str, terms: list[str]) -> bool:
        return any(term and term in text for term in terms)

    @staticmethod
    def _recipe_match_text(recipe: dict[str, Any]) -> str:
        raw_text = recipe.get("raw_text") or {}
        search_meta = recipe.get("search_meta") or {}
        values = [
            recipe.get("title", ""),
            recipe.get("source", ""),
            recipe.get("book_name", ""),
            recipe.get("index_text", ""),
            recipe.get("description", ""),
            raw_text.get("trs_text", "") if isinstance(raw_text, dict) else "",
            " ".join(str(value) for value in search_meta.get("ingredients_flat", []) or []),
        ]
        return " ".join(str(value or "") for value in values)

    @staticmethod
    def _doc_match_text(doc) -> str:
        metadata = getattr(doc, "metadata", {}) or {}
        values = [
            getattr(doc, "page_content", "") or "",
            metadata.get("title", ""),
            metadata.get("source", ""),
            metadata.get("book_name", ""),
            metadata.get("ingredients", ""),
            metadata.get("index_text", ""),
        ]
        return " ".join(str(value or "") for value in values)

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
            QueryType.ATTRIBUTE_DETAIL: 2,
            QueryType.PROCEDURE_DETAIL: 2,
            QueryType.COMPARE: 4,
            QueryType.RECOMMEND: 2,
            QueryType.INGREDIENT_SEARCH: 2,
            QueryType.UNKNOWN: 2,
        }.get(query_type, settings.FINAL_TOP_K)

    @staticmethod
    def _compact_doc_text(doc) -> str:
        title = doc.metadata.get("title", "")
        source = doc.metadata.get("source", "")
        content = doc.page_content[:700]
        return f"title: {title}\nsource: {source}\n{content}"

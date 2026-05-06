"""RAG 검색 계층. 검색, rerank, 중복 제거, context 생성 담당."""

import pickle
import re
from pathlib import Path
from typing import Any

import torch
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.vectorstores import FAISS
from sentence_transformers import CrossEncoder

from app.ai.sool_pipeline.embedder import GmsEmbeddings
from app.ai.sool_pipeline.llm import rewrite_followup_question
from app.ai.sool_pipeline.types import SoolIntent
from app.core.config import settings


class RAGEngine:
    """RAG 전체 검색 엔진. FAISS + BM25 + CrossEncoder rerank 실행함."""

    def __init__(self, recipes: list[dict[str, Any]], ingredients: list[str] | None = None):
        """인덱스, BM25, reranker, 원본 레시피 메타 로드함."""
        embeddings = GmsEmbeddings()

        # FAISS_INDEX_PATH 기준으로 LangChain FAISS 저장쌍 로드함.
        faiss_index_dir, faiss_index_name = self._resolve_faiss_load_args()
        self.vectorstore = FAISS.load_local(
            faiss_index_dir,
            embeddings,
            index_name=faiss_index_name,
            allow_dangerous_deserialization=True,
        )
        self.faiss_retriever = self.vectorstore.as_retriever(search_kwargs={"k": settings.FAISS_K})

        # BM25 키워드 검색기 로드함.
        with open(settings.bm25_pkl_path, "rb") as f:
            self.bm25 = pickle.load(f)
        self.bm25.k = settings.BM25_K
        self.retriever_cache = {}

        # CrossEncoder reranker 로드함.
        device = settings.RERANKER_DEVICE
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.reranker = CrossEncoder(settings.RERANKER_MODEL, device=device)

        # recipe_id 기준 원본 데이터 조회용 map 구성함.
        self.recipe_map = {
            item["recipe_id"]: item
            for item in recipes
            if item.get("recipe_id")
        }

        # 재료 검색 보정용 전체 재료 목록 구성함.
        ingredient_set = set(ingredients or [])
        for item in recipes:
            for ingredient in item.get("search_meta", {}).get("ingredients_flat", []):
                if ingredient:
                    ingredient_set.add(ingredient)
        self.all_ingredients = sorted(ingredient_set, key=len, reverse=True)

    @staticmethod
    def _resolve_faiss_load_args() -> tuple[Path, str]:
        """FAISS_INDEX_PATH/FAISS_INDEX_PKL_PATH에서 load_local 인자 추출함."""
        if settings.faiss_index_path:
            index_path = settings.faiss_index_path
            pkl_path = settings.faiss_index_pkl_path or index_path.with_suffix(".pkl")
            if pkl_path.parent != index_path.parent or pkl_path.stem != index_path.stem:
                raise ValueError("FAISS_INDEX_PATH와 FAISS_INDEX_PKL_PATH는 같은 폴더와 같은 파일명 stem이어야 함")
            return index_path.parent, index_path.stem

        # 구버전 env 호환용. 가능하면 FAISS_INDEX_PATH 사용 권장함.
        return settings.faiss_index_dir, "index"

    def rewrite_query(self, query: str, intent: str = SoolIntent.UNKNOWN, session=None):
        """연계질문이면 이전 대화 기반 독립 질문으로 재작성함."""
        if not self._should_rewrite_query(query, session):
            return query

        try:
            return rewrite_followup_question(query, session.history)
        except Exception:
            return query

    @staticmethod
    def _should_rewrite_query(query: str, session=None):
        """짧은 질문이나 지시어 포함 질문이면 재작성 대상으로 판단함."""
        if not session or not getattr(session, "history", None):
            return False

        q = query.strip()
        followup_markers = [
            "그럼", "그러면", "그건", "그거", "이건", "이거", "저건", "저거",
            "거기", "그 술", "그 레시피", "그 문헌", "앞에서", "방금", "아까",
            "발효", "기간", "재료", "비율", "맛", "도수", "과정", "출처",
        ]
        if len(q) <= 18:
            return True
        return any(marker in q for marker in followup_markers)

    def retrieve_and_rerank(
        self,
        refined_query: str,
        intent: str = SoolIntent.UNKNOWN,
        found_titles: list[str] | None = None,
        found_sources: list[str] | None = None,
    ):
        """검색부터 rerank까지 실행함. 최종 후보 문서 리스트 반환함."""
        retriever = self.get_dynamic_retriever(intent)
        initial_docs = retriever.invoke(refined_query) or []

        # 룰 라우터가 제목/출처를 찾았으면 해당 문서 우선 주입함.
        initial_docs = self._inject_exact_matches(initial_docs, found_titles, found_sources)

        # 재료 검색이면 질문 속 재료명을 추출해서 실제 재료 매칭에 보정 줌.
        keyword_boosts = self._extract_keyword_boosts(refined_query, intent)
        if keyword_boosts:
            try:
                keyword_only_docs = self.bm25.invoke(" ".join(keyword_boosts))
                initial_docs = keyword_only_docs[:10] + initial_docs
            except Exception:
                pass

        # 중복 제거 후 리랭크 후보 추출함.
        initial_docs = self._unique_by_content(initial_docs)
        candidates = initial_docs[:getattr(settings, "RERANK_CANDIDATE_K", 15)]

        if not candidates:
            return []

        # CrossEncoder rerank 실행함.
        pairs = [[refined_query, self._compact_doc_text(doc)] for doc in candidates]
        scores = self.reranker.predict(pairs)

        for i, doc in enumerate(candidates):
            score = float(scores[i])
            if keyword_boosts and self._doc_has_any_keyword(doc, keyword_boosts):
                score += 50.0
            doc.metadata["rerank_score"] = score

        ranked = sorted(candidates, key=lambda x: x.metadata.get("rerank_score", -10.0), reverse=True)
        
        # 리랭커 점수(신뢰도)가 너무 낮은 경우 버림
        ranked = [doc for doc in ranked if doc.metadata.get("rerank_score", -10.0) >= 0.1]
        
        ranked = self.dedupe_docs(ranked, intent=intent)
        return ranked[:self.get_final_k(intent)]

    def build_context(self, docs: list, intent: str = SoolIntent.UNKNOWN):
        """LLM에 넣을 context 생성함. intent별 문서 수와 글자 수 제한 다르게 둠."""
        max_docs = {
            SoolIntent.RECIPE_DETAIL: 3,
            SoolIntent.COMPARE: 4,
            SoolIntent.RECOMMEND: 4,
            SoolIntent.INGREDIENT_SEARCH: 4,
            SoolIntent.UNKNOWN: 3,
        }.get(intent, 3)
        max_chars_per_doc = {
            SoolIntent.RECIPE_DETAIL: 900,
            SoolIntent.COMPARE: 700,
            SoolIntent.RECOMMEND: 650,
            SoolIntent.INGREDIENT_SEARCH: 650,
            SoolIntent.UNKNOWN: 700,
        }.get(intent, 700)
        max_total_chars = {
            SoolIntent.RECIPE_DETAIL: 2600,
            SoolIntent.COMPARE: 2800,
            SoolIntent.RECOMMEND: 2400,
            SoolIntent.INGREDIENT_SEARCH: 2400,
            SoolIntent.UNKNOWN: 2200,
        }.get(intent, 2200)

        context_blocks = []
        total_len = 0
        for i, doc in enumerate(docs[:max_docs], 1):
            content = doc.page_content.strip()[:max_chars_per_doc]
            title = doc.metadata.get("title", "제목 없음")
            source = doc.metadata.get("source", "출처 미상")
            header = f"[참고 정보 {i}] {title} ({source})"
            block = f"{header}\n{content}"
            if total_len + len(block) > max_total_chars:
                break
            context_blocks.append(block)
            total_len += len(block)

        return "\n\n---\n\n".join(context_blocks)

    def docs_to_payload(self, docs: list) -> list[dict[str, Any]]:
        """Swagger 응답용 문서 payload로 변환함."""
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

    def get_dynamic_retriever(self, intent: str):
        """intent별 BM25/FAISS 가중치로 EnsembleRetriever 생성함."""
        if intent in self.retriever_cache:
            return self.retriever_cache[intent]

        bm25_w, faiss_w = self.get_weights_by_intent(intent)
        retriever = EnsembleRetriever(
            retrievers=[self.bm25, self.faiss_retriever],
            weights=[bm25_w, faiss_w],
        )
        self.retriever_cache[intent] = retriever
        return retriever

    @staticmethod
    def get_weights_by_intent(intent: str):
        """검색 가중치 반환함. 비교 질문은 FAISS 비중 높임."""
        if intent == SoolIntent.COMPARE:
            return 0.3, 0.7
        return 0.5, 0.5

    def dedupe_docs(self, docs: list, intent: str = SoolIntent.UNKNOWN):
        """같은 레시피/제목 문서가 과하게 반복되지 않게 제거함."""
        result = []
        seen_keys = set()
        recipe_count = {}
        title_count = {}

        max_per_recipe = {
            SoolIntent.RECIPE_DETAIL: 2,
            SoolIntent.COMPARE: 1,
            SoolIntent.RECOMMEND: 1,
            SoolIntent.INGREDIENT_SEARCH: 1,
            SoolIntent.UNKNOWN: 1,
        }.get(intent, 1)

        max_per_title = {
            SoolIntent.RECIPE_DETAIL: 3,
            SoolIntent.COMPARE: 2,
            SoolIntent.RECOMMEND: 1,
            SoolIntent.INGREDIENT_SEARCH: 1,
            SoolIntent.UNKNOWN: 2,
        }.get(intent, 1)
        dropped_count_by_title = {}

        for doc in docs:
            recipe_id = doc.metadata.get("recipe_id")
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

        already_marked = set()
        for doc in result:
            title = doc.metadata.get("title", "")
            if title and title in dropped_count_by_title and title not in already_marked:
                doc.metadata["dropped_duplicates"] = dropped_count_by_title[title]
                already_marked.add(title)

        return result

    @staticmethod
    def get_final_k(intent: str):
        """최종 반환 문서 수 결정함."""
        return {
            SoolIntent.RECIPE_DETAIL: 3,
            SoolIntent.COMPARE: 4,
            SoolIntent.RECOMMEND: 4,
            SoolIntent.INGREDIENT_SEARCH: 4,
            SoolIntent.UNKNOWN: 3,
        }.get(intent, getattr(settings, "FINAL_TOP_K", 3))

    def _inject_exact_matches(self, initial_docs: list, found_titles: list[str] | None, found_sources: list[str] | None):
        """룰 라우터가 찾은 제목/출처 문서를 검색 결과 앞에 강제 주입함."""
        injected = []
        try:
            if found_titles and found_sources:
                for title in found_titles:
                    for source in found_sources:
                        results = self.vectorstore.similarity_search(f"{source} {title}", k=30)
                        injected.extend(
                            d for d in results
                            if d.metadata.get("title") == title and d.metadata.get("source") == source
                        )
            elif found_titles:
                for title in found_titles:
                    results = self.vectorstore.similarity_search(title, k=20)
                    injected.extend(d for d in results if d.metadata.get("title") == title)
            elif found_sources:
                for source in found_sources:
                    results = self.vectorstore.similarity_search(source, k=20)
                    injected.extend(d for d in results if d.metadata.get("source") == source)
        except Exception:
            injected = []

        return injected[:10] + initial_docs if injected else initial_docs

    def _extract_keyword_boosts(self, refined_query: str, intent: str):
        """재료 검색 intent에서 질문에 들어간 재료명 추출함."""
        if intent != SoolIntent.INGREDIENT_SEARCH:
            return []

        boosts = []
        query_no_space = refined_query.replace(" ", "")
        for ingredient in self.all_ingredients:
            ing_no_space = ingredient.replace(" ", "")
            if not ing_no_space:
                continue
            if len(ing_no_space) == 1:
                pattern = rf"(?:^|\s){re.escape(ing_no_space)}(?:\s|$)"
                if re.search(pattern, refined_query):
                    boosts.append(ingredient)
            elif ing_no_space in query_no_space:
                boosts.append(ingredient)
        return boosts

    def _doc_has_any_keyword(self, doc, keyword_boosts: list[str]):
        """문서의 실제 레시피 재료 목록에 추출 재료가 있는지 확인함."""
        recipe_id = doc.metadata.get("recipe_id")
        if not recipe_id or recipe_id not in self.recipe_map:
            return False
        real_ingredients = self.recipe_map[recipe_id].get("search_meta", {}).get("ingredients_flat", [])
        return any(kb in real_ingredients for kb in keyword_boosts)

    @staticmethod
    def _unique_by_content(docs: list):
        """본문이 같은 문서 중복 제거함."""
        unique = []
        seen_contents = set()
        for doc in docs:
            if doc.page_content not in seen_contents:
                unique.append(doc)
                seen_contents.add(doc.page_content)
        return unique

    @staticmethod
    def _compact_doc_text(doc):
        """reranker 입력용으로 메타데이터와 본문을 짧게 합침."""
        title = doc.metadata.get("title", "")
        source = doc.metadata.get("source", "")
        content = doc.page_content[:700]
        return (
            f"title: {title}\n"
            f"source: {source}\n"
            f"{content}"
        )

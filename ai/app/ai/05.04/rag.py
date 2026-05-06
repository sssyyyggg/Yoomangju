import json
import time
import torch
from typing import List

import pickle
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.vectorstores import FAISS
from embedder import GmsEmbeddings
from config import settings
from llm import generate_answer
from sentence_transformers import CrossEncoder


class SoolChatSession:
    def __init__(self):
        self.history = []
        self.last_action = None
        self.pending_results = []

    def update(self, user_q: str, ai_a: str):
        self.history.append({"q": user_q, "a": ai_a})
        if len(self.history) > 3:
            self.history.pop(0)


class RAGEngine:
    def __init__(self):
        embeddings = GmsEmbeddings()

        self.vectorstore = FAISS.load_local(
            settings.FAISS_INDEX_DIR,
            embeddings,
            allow_dangerous_deserialization=True,
        )

        self.faiss_retriever = self.vectorstore.as_retriever(
            search_kwargs={"k": settings.FAISS_K}
        )

        with open(settings.BM25_PKL_PATH, "rb") as f:
            self.bm25 = pickle.load(f)

        self.bm25.k = settings.BM25_K
        self.retriever_cache = {}

        device = "cuda" if torch.cuda.is_available() else "cpu"
        self.reranker = CrossEncoder(
            "BAAI/bge-reranker-v2-m3",
            device=device,
        )

        with open(settings.DATA_PATH, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        self.recipe_map = {
            item["recipe_id"]: item
            for item in raw_data
            if item.get("recipe_id")
        }

        self.all_ingredients = set()
        for item in raw_data:
            meta = item.get("search_meta", {})
            ingrs = meta.get("ingredients_flat", [])
            for ing in ingrs:
                if ing:
                    self.all_ingredients.add(ing)
        # 긴 재료명부터 우선 매칭되도록 길이 역순 정렬
        self.all_ingredients = sorted(list(self.all_ingredients), key=len, reverse=True)

    # ── 헬퍼: recipe_map에서 source 가져오기 ──
    def _get_source(self, doc):
        """메타데이터에 source가 없으면 recipe_map에서 조회"""
        recipe_id = doc.metadata.get("recipe_id")
        if recipe_id and recipe_id in self.recipe_map:
            return self.recipe_map[recipe_id].get("source", "출처 미상")
        return "출처 미상"

    def _get_trs_text(self, doc):
        """recipe_map에서 trs_text 원문 가져오기"""
        recipe_id = doc.metadata.get("recipe_id")
        if recipe_id and recipe_id in self.recipe_map:
            return self.recipe_map[recipe_id].get("raw_text", {}).get("trs_text", "")
        return ""

    def ask(self, session: SoolChatSession, user_input: str, intent: str = "UNKNOWN", found_titles: list = None, found_sources: list = None):
        
        # 시간 확인용 t0, t1
        t0 = time.time()
        refined_query = self.rewrite_query(session, user_input, intent=intent)
        print(f"[TIME] rewrite: {time.time() - t0:.2f}s")
        t1 = time.time()
        docs = self.retrieve_and_rerank(refined_query, intent=intent, found_titles=found_titles, found_sources=found_sources)
        print(f"[TIME] retrieve+rerank: {time.time() - t1:.2f}s")


        if not docs:
            return "죄송합니다. 관련 정보를 찾을 수 없습니다.", refined_query
        
        t2 = time.time()    
        template_answer = self.try_template_answer(refined_query, docs, intent)
        print(f"[TIME] template: {time.time() - t2:.2f}s")

        if template_answer:
            final_response = (
            f"{template_answer}\n\n"
            f"---\n"
            f"🧾 응답 방식: 템플릿 응답 (LLM 호출 없음)\n"
            f"{self.format_evidence(docs)}"
        )
            session.update(user_input, final_response)

            print(f"[TIME] total (no LLM): {time.time() - t0:.2f}s")

            return final_response, refined_query
        
        if intent in ["RECOMMEND", "INGREDIENT_SEARCH"] and not self.should_call_llm(intent, refined_query, docs):
            fallback = self.fallback_template_answer(docs, intent=intent)

            final_response = (
                f"{fallback}\n\n"
                f"---\n"
                f"🧾 응답 방식: fallback 템플릿 (LLM 호출 없음)\n"
                f"{self.format_evidence(docs)}"
            )

            session.update(user_input, final_response)

            print(f"[TIME] total (fallback, no LLM): {time.time() - t0:.2f}s")

            return final_response, refined_query
        

        t3 = time.time()
        context = self.build_context(docs, intent=intent)

        
        answer = generate_answer(
            refined_query,
            context,
            intent=intent,
        )
        print(f"[TIME] LLM: {time.time() - t3:.2f}s")

        print(f"[TIME] total: {time.time() - t0:.2f}s")        
        final_response = (
        f"{answer}\n\n"
        f"---\n"
        f"🧾 응답 방식: LLM 생성 응답\n"
        f"{self.format_evidence(docs)}"
    )
      

        session.update(user_input, final_response)

        return final_response, refined_query

    def rewrite_query(self, session: SoolChatSession, query: str, intent: str = "UNKNOWN"):
        return query
    

    def get_weights_by_intent(self, intent):
        if intent == "INGREDIENT_SEARCH":
            return 0.5, 0.5 

        if intent == "RECOMMEND":
            return 0.5, 0.5

        if intent == "RECIPE_DETAIL":
            return 0.5, 0.5

        if intent == "COMPARE":
            return 0.3, 0.7

        return 0.5, 0.5


    def get_dynamic_retriever(self, intent):
        if intent in self.retriever_cache:
            return self.retriever_cache[intent]

        bm25_w, faiss_w = self.get_weights_by_intent(intent)

        retriever = EnsembleRetriever(
            retrievers=[self.bm25, self.faiss_retriever],
            weights=[bm25_w, faiss_w],
        )

        self.retriever_cache[intent] = retriever
        return retriever

    def retrieve_and_rerank(self, refined_query: str, intent: str = "UNKNOWN", found_titles: list = None, found_sources: list = None):
        retriever = self.get_dynamic_retriever(intent)
        initial_docs = retriever.invoke(refined_query)

        if not initial_docs:
            initial_docs = []
            
        # 강제 주입 로직 - title 기반 매칭 (source는 메타데이터에 없으므로 recipe_map으로 검증)
        injected = []
        try:
            if found_titles and found_sources:
                for title in found_titles:
                    for source in found_sources:
                        results = self.vectorstore.similarity_search(f"{source} {title}", k=30)
                        matched = [
                            d for d in results
                            if d.metadata.get("title") == title
                            and self._get_source(d) == source
                        ]
                        injected.extend(matched[:3])
            elif found_titles:
                for title in found_titles:
                    results = self.vectorstore.similarity_search(title, k=20)
                    matched = [d for d in results if d.metadata.get("title") == title]
                    injected.extend(matched[:5])
            elif found_sources:
                for source in found_sources:
                    results = self.vectorstore.similarity_search(source, k=20)
                    matched = [d for d in results if self._get_source(d) == source]
                    injected.extend(matched[:5])

            if injected:
                initial_docs = injected + initial_docs
        except Exception as e:
            print(f"[RAG] 강제 주입 실패: {e}")

        #  [다국어 리랭커 및 BM25 한계 극복](키워드 주입 & 부스팅)
        keyword_boosts = []
        if intent == "INGREDIENT_SEARCH":
            import re
            query_no_space = refined_query.replace(" ", "")
            for ing in self.all_ingredients:
                ing_no_space = ing.replace(" ", "")
                if not ing_no_space:
                    continue
                
                if len(ing_no_space) == 1:
                    pattern = rf"(?:^|\s){ing_no_space}(?:[은는이가을를도만로랑과와]|들어간|들어가는|넣은|넣어|섞은|섞어|\s|$)"
                    if re.search(pattern, refined_query):
                        keyword_boosts.append(ing)
                else:
                    if ing_no_space in query_no_space:
                        keyword_boosts.append(ing)
            
            if keyword_boosts:
                try:
                    keyword_only_docs = self.bm25.invoke(" ".join(keyword_boosts))
                    initial_docs = keyword_only_docs[:10] + initial_docs
                    print(f"[RAG] 키워드 강제 주입 완료: {keyword_boosts}")
                except Exception as e:
                    pass

        # 중복 문서 제거
        unique_initial = []
        seen_contents = set()
        for d in initial_docs:
            if d.page_content not in seen_contents:
                unique_initial.append(d)
                seen_contents.add(d.page_content)

        # section/chunk_type 필터 제거 — 통합 청크이므로 불필요
        initial_docs = unique_initial

        candidate_limit = getattr(settings, "RERANK_CANDIDATE_K", 15)
        candidates = initial_docs[:candidate_limit]

        pairs = [
            [refined_query, self._compact_doc_text(doc)]
            for doc in candidates
        ]

        scores = self.reranker.predict(pairs)

        for i, doc in enumerate(candidates):
            score = float(scores[i])
            
            # 재료 검색의 경우 키워드가 실제로 포함된 문서는 1위로 강제 고정
            if keyword_boosts:
                recipe_id = doc.metadata.get("recipe_id")
                if recipe_id and recipe_id in self.recipe_map:
                    real_ingredients = self.recipe_map[recipe_id].get("search_meta", {}).get("ingredients_flat", [])
                    if any(kb in real_ingredients for kb in keyword_boosts):
                        score += 50.0
                        
            doc.metadata["rerank_score"] = score

        ranked = sorted(
            candidates,
            key=lambda x: x.metadata.get("rerank_score", -10.0),
            reverse=True,
        )

        # 리랭커 점수(신뢰도)가 너무 낮은 경우 버림 
        filtered_ranked = [doc for doc in ranked if doc.metadata.get("rerank_score", -10.0) >= 0.1]

        ranked = self.dedupe_docs(filtered_ranked, intent=intent)

        return ranked[:self.get_final_k(intent)]

    def dedupe_docs(self, docs: List, intent: str = "UNKNOWN"):
        result = []
        seen_keys = set()
        recipe_count = {}
        title_count = {}

        max_per_recipe = {
            "RECIPE_DETAIL": 2,
            "COMPARE": 1,
            "RECOMMEND": 1,
            "INGREDIENT_SEARCH": 1,
            "UNKNOWN": 1,
        }.get(intent, 1)

        max_per_title = {
            "RECIPE_DETAIL": 3,
            "COMPARE": 2,
            "RECOMMEND": 1,
            "INGREDIENT_SEARCH": 1,
            "UNKNOWN": 2,
        }.get(intent, 1)

        dropped_count_by_title = {}

        for doc in docs:
            recipe_id = doc.metadata.get("recipe_id")
            title = doc.metadata.get("title", "")
            content_key = doc.page_content[:100]

            # section 키 제거 → recipe_id + content_key로 중복 판별
            key = (recipe_id, content_key)

            if key in seen_keys:
                if title: dropped_count_by_title[title] = dropped_count_by_title.get(title, 0) + 1
                continue

            current_recipe_count = recipe_count.get(recipe_id, 0)
            current_title_count = title_count.get(title, 0)

            if recipe_id and current_recipe_count >= max_per_recipe:
                if title: dropped_count_by_title[title] = dropped_count_by_title.get(title, 0) + 1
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

        # 첫 번째로 뽑힌 문서의 메타데이터에 얼마나 더 있었는지 기록해 둠
        already_marked = set()
        for doc in result:
            title = doc.metadata.get("title", "")
            if title and title in dropped_count_by_title and title not in already_marked:
                doc.metadata["dropped_duplicates"] = dropped_count_by_title[title]
                already_marked.add(title)

        return result

    def build_context(self, docs: List, intent: str = "UNKNOWN"):
        """
        LLM에 전달할 컨텍스트 구성.
        검색은 index_text 청크로 하되, 답변용 원문은 trs_text를 recipe_map에서 가져옴.
        """
        max_docs = {
            "RECIPE_DETAIL": 3,
            "COMPARE": 4,
            "RECOMMEND": 4,
            "INGREDIENT_SEARCH": 4,
            "UNKNOWN": 3,
        }.get(intent, 3)

        max_chars_per_doc = {
            "RECIPE_DETAIL": 900,
            "COMPARE": 700,
            "RECOMMEND": 650,
            "INGREDIENT_SEARCH": 650,
            "UNKNOWN": 700,
        }.get(intent, 700)

        max_total_chars = {
            "RECIPE_DETAIL": 2600,
            "COMPARE": 2800,
            "RECOMMEND": 2400,
            "INGREDIENT_SEARCH": 2400,
            "UNKNOWN": 2200,
        }.get(intent, 2200)

        context_blocks = []
        total_len = 0
        seen_recipe_ids = set()

        for i, doc in enumerate(docs[:max_docs], 1):
            recipe_id = doc.metadata.get("recipe_id")
            title = doc.metadata.get("title", "알 수 없음")
            source = self._get_source(doc)
            dropped = doc.metadata.get("dropped_duplicates", 0)

            # trs_text 원문을 답변용으로 사용
            trs_text = self._get_trs_text(doc)
            if trs_text:
                content = trs_text[:max_chars_per_doc]
            else:
                # trs_text가 없으면 page_content(index_text) fallback
                content = doc.page_content.strip()[:max_chars_per_doc]

            header = f"[참고 정보 {i}] {title} ({source})"
            if dropped > 0:
                header += f" — 현재 출처 외에도 {dropped}건의 문헌 기록이 더 존재함"
                
            block = f"{header}\n{content}"

            if total_len + len(block) > max_total_chars:
                break

            context_blocks.append(block)
            total_len += len(block)

        return "\n\n---\n\n".join(context_blocks)

    def try_template_answer(self, query: str, docs: List, intent: str):
        """
        LLM 호출 줄이기용.
        추천/재료 검색 중 단순 리스트형이면 템플릿으로 바로 답변.
        """

        if intent not in ["RECOMMEND", "INGREDIENT_SEARCH"]:
            return None

        list_markers = ["뭐 있어", "알려줘", "추천", "찾아줘", "목록", "리스트"]

        if not any(m in query for m in list_markers):
            return None

        lines = ["조건에 맞는 술로는 아래 항목들이 관련성이 높습니다."]

        for i, doc in enumerate(docs[:4], 1):
            title = doc.metadata.get("title", "알 수 없음")
            source = self._get_source(doc)
            dropped = doc.metadata.get("dropped_duplicates", 0)

            # 템플릿 답변에서도 trs_text 사용
            trs_text = self._get_trs_text(doc)
            if trs_text:
                preview = trs_text.replace("\n", " ")
            else:
                preview = doc.page_content.replace("\n", " ")
            preview = preview[:170] + "..." if len(preview) > 170 else preview

            if dropped > 0:
                title_display = f"{title} ({source} 외 {dropped}건 문헌 존재)"
            else:
                title_display = f"{title} ({source})"

            lines.append(
                f"\n{i}. **{title_display}**\n"
                f"   - {preview}"
            )

        return "\n".join(lines)

    def get_final_k(self, intent: str):
        return {
            "RECIPE_DETAIL": 3,
            "COMPARE": 4,
            "RECOMMEND": 4,
            "INGREDIENT_SEARCH": 4,
            "UNKNOWN": 3,
        }.get(intent, getattr(settings, "FINAL_TOP_K", 3))

    def _compact_doc_text(self, doc):
        """리랭커에 넘길 compact 텍스트 — recipe_map에서 source 보충"""
        title = doc.metadata.get("title", "")
        source = self._get_source(doc)
        content = doc.page_content[:700]

        return (
            f"술 이름: {title}\n"
            f"출처: {source}\n"
            f"{content}"
        )

    def format_evidence(self, docs):
        lines = ["📍 검색 근거:"]

        for i, doc in enumerate(docs, 1):
            title = doc.metadata.get("title", "알 수 없음")
            source = self._get_source(doc)
            score = doc.metadata.get("rerank_score", 0.0)

            lines.append(
                f"{i}. {title} ({source}) "
                f"[신뢰도: {score:.2f}]"
            )

        return "\n".join(lines)
    
    def should_call_llm(self, intent, query, docs):
        if intent in ["COMPARE", "UNKNOWN"]:
            return True

        if intent == "RECOMMEND":
            return False

        if intent == "INGREDIENT_SEARCH":
            return False

        if intent == "RECIPE_DETAIL":
            return True

        return True


    def fallback_template_answer(self, docs, intent="UNKNOWN"):
        if not docs:
            return "관련 정보를 찾지 못했습니다."

        if intent in ["RECOMMEND", "INGREDIENT_SEARCH"]:
            lines = ["조건에 맞는 술 후보는 아래와 같습니다."]

            for i, doc in enumerate(docs[:4], 1):
                title = doc.metadata.get("title", "알 수 없음")
                source = self._get_source(doc)
                dropped = doc.metadata.get("dropped_duplicates", 0)

                trs_text = self._get_trs_text(doc)
                if trs_text:
                    preview = trs_text.replace("\n", " ")
                else:
                    preview = doc.page_content.replace("\n", " ")
                preview = preview[:160] + "..." if len(preview) > 160 else preview

                if dropped > 0:
                    title_display = f"{title} ({source} 외 {dropped}건 문헌 존재)"
                else:
                    title_display = f"{title} ({source})"

                lines.append(
                    f"\n{i}. **{title_display}**\n"
                    f"   - {preview}"
                )

            return "\n".join(lines)

        lines = ["관련성이 높은 정보를 찾았습니다."]

        for i, doc in enumerate(docs[:3], 1):
            title = doc.metadata.get("title", "알 수 없음")
            source = self._get_source(doc)
            dropped = doc.metadata.get("dropped_duplicates", 0)
            
            if dropped > 0:
                title_display = f"{title} ({source} 외 {dropped}건 문헌 존재)"
            else:
                title_display = f"{title} ({source})"
                
            lines.append(f"\n{i}. **{title_display}**")

        return "\n".join(lines)  
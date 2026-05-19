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
from app.ai.sool_pipeline.query_analyzer import QueryAnalyzer
from app.ai.sool_pipeline.types import ContextResolution, SoolIntent
from app.core.config import settings


class RAGEngine:
    """RAG 전체 검색 엔진. FAISS + BM25 + CrossEncoder rerank 실행함."""

    def __init__(
        self,
        recipes: list[dict[str, Any]],
        ingredients: list[str] | None = None,
        faiss_index_dir: Path | None = None,
        faiss_index_name: str | None = None,
        bm25_pkl_path: Path | None = None,
        domain: str = "traditional",
    ):
        """인덱스, BM25, reranker, 원본 레시피 메타 로드함."""
        embeddings = GmsEmbeddings()

        # FAISS_INDEX_PATH 기준으로 LangChain FAISS 저장쌍 로드함.
        self.domain = domain
        faiss_index_dir, faiss_index_name = self._resolve_faiss_load_args(faiss_index_dir, faiss_index_name)
        self.vectorstore = FAISS.load_local(
            faiss_index_dir,
            embeddings,
            index_name=faiss_index_name,
            allow_dangerous_deserialization=True,
        )
        self.faiss_retriever = self.vectorstore.as_retriever(search_kwargs={"k": settings.FAISS_K})

        # BM25 키워드 검색기 로드함.
        self.bm25_pkl_path = bm25_pkl_path or settings.bm25_pkl_path
        with open(self.bm25_pkl_path, "rb") as f:
            self.bm25 = pickle.load(f)
        self.bm25.k = settings.BM25_K
        self.retriever_cache = {}

        # CrossEncoder reranker 로드함.
        device = settings.RERANKER_DEVICE
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.reranker = CrossEncoder(settings.RERANKER_MODEL, device=device)
        
        self._all_recipe_ids = [r_id for r_id in recipes if r_id.get("recipe_id")]

        # recipe_id 기준 원본 데이터 조회용 map 구성함.
        self.recipe_map = {
            item["recipe_id"]: item
            for item in recipes
            if item.get("recipe_id")
        }

        # 재료 매핑 데이터 로드함.
        mapping_data = {}
        mapping_path = settings.mapping_map_path()
        if mapping_path and mapping_path.exists():
            import json
            try:
                with open(mapping_path, "r", encoding="utf-8") as f:
                    mapping_data = json.load(f)
            except Exception:
                pass

        # 로컬 사전 파일 로드하여 동의어 자동 확장 및 대표명 매핑 지원
        self.ingredient_mapping = {}
        BLACKLIST_INGREDIENTS = {"술", "물", "밥", "기름"}
        try:
            dict_path = (
                settings.modern_ingredient_dict_path 
                if self.domain == "modern" 
                else settings.traditional_ingredient_dict_path
            )
            if dict_path and dict_path.exists():
                import json
                with open(dict_path, "r", encoding="utf-8") as f:
                    dict_list = json.load(f)
                    for item in dict_list:
                        name = item.get("name")
                        aliases = item.get("aliases", [])
                        if name and name not in BLACKLIST_INGREDIENTS:
                            for alias in aliases:
                                if alias and alias not in BLACKLIST_INGREDIENTS:
                                    self.ingredient_mapping[alias] = name
        except Exception:
            pass

        # 재료 검색 보정용 전체 재료 목록 구성함.
        ingredient_set = set(ingredients or [])
        for item in recipes:
            for ingredient in item.get("search_meta", {}).get("ingredients_flat", []):
                if ingredient:
                    ingredient_set.add(ingredient)
        
        # 사전에 기재된 동의어들도 재료 사전에 주입하여 분석기가 인식하도록 함
        if self.ingredient_mapping:
            ingredient_set.update(self.ingredient_mapping.keys())
            
        self.all_ingredients = sorted(ingredient_set, key=len, reverse=True)
        self.analyzer = QueryAnalyzer(self.all_ingredients, mapping_data=mapping_data)

        # recipe_id → ingredients_flat 평탄화 캐시. 매 요청 중첩 dict 접근 제거용.
        self._ingredients_by_recipe_id: dict[str, list[str]] = {
            r_id: item.get("search_meta", {}).get("ingredients_flat", [])
            for r_id, item in self.recipe_map.items()
        }

        # recipe_id → Document 리스트 매핑. init 시 한 번만 구성해 inject 시 O(1) 조회함.
        self._docs_by_recipe_id: dict[str, list] = {}
        try:
            for doc in self.bm25.docs:
                r_id = doc.metadata.get("recipe_id")
                if r_id:
                    self._docs_by_recipe_id.setdefault(r_id, []).append(doc)
        except Exception:
            pass

    @staticmethod
    def _resolve_faiss_load_args(
        faiss_index_dir: Path | None = None,
        faiss_index_name: str | None = None,
    ) -> tuple[Path, str]:
        """FAISS_INDEX_PATH/FAISS_INDEX_PKL_PATH에서 load_local 인자 추출함."""
        if faiss_index_dir and faiss_index_name:
            return faiss_index_dir, faiss_index_name

        if settings.faiss_index_path:
            index_path = settings.faiss_index_path
            pkl_path = settings.faiss_index_pkl_path or index_path.with_suffix(".pkl")
            if pkl_path.parent != index_path.parent or pkl_path.stem != index_path.stem:
                raise ValueError("FAISS_INDEX_PATH와 FAISS_INDEX_PKL_PATH는 같은 폴더와 같은 파일명 stem이어야 함")
            return index_path.parent, index_path.stem

        # 구버전 env 호환용. 가능하면 FAISS_INDEX_PATH 사용 권장함.
        return settings.faiss_index_dir, "index"

    def retrieve_and_rerank(
        self,
        refined_query: str,
        intent: str = SoolIntent.UNKNOWN,
        target_recipe_ids: list[str] | None = None,
        is_expansion: bool = False,
        context: ContextResolution | None = None,
    ):
        """검색부터 rerank까지 실행함. 최종 후보 문서 리스트 반환함."""
        # 1. 질문 분석
        analysis = self.analyzer.analyze(refined_query)
        
        if self.ingredient_mapping:
            if analysis.get("positive"):
                analysis["positive"] = list(set(self.ingredient_mapping.get(ing, ing) for ing in analysis["positive"]))
            if analysis.get("negative"):
                analysis["negative"] = list(set(self.ingredient_mapping.get(ing, ing) for ing in analysis["negative"]))
                
        is_negative_query = bool(analysis["negative"])
        
        # 재료 및 특징 키워드들을 조기에 정적 바인딩하여 모든 스텝에서 오류 없이 접근할 수 있게 함
        pos_ing = list(analysis.get("positive", []))
        expanded = analysis.get("expanded_terms", [])
        expanded_list = [t.strip() for t in expanded.split() if t.strip()] if isinstance(expanded, str) else [t.strip() for t in expanded if t.strip()]
        features = list(analysis.get("features", []))
        keyword_boosts = list(set(pos_ing + expanded_list))
        
        # 조기 차단 장벽 완화: 파싱 실패 시 완전 차단하지 말고 기본 검색이라도 돌도록 수정
        is_positive_ing_search = (intent == SoolIntent.INGREDIENT_SEARCH and 
                                  any(re.search(p, refined_query) for p in [r"(?<!안)(?<!안\s)들어간", r"(?<!안)(?<!안\s)들어가는", r"(?<!안)(?<!안\s)넣은", r"포함된", r"함유"]))
        
        # 2. 부정 조건 Forbidden List 생성
        forbidden_ids = set()
        
        # '비슷한', '유사한', '같은' 키워드가 들어간 질문인 경우 자기 자신을 추천 목록에서 원천 제외시킵니다.
        is_similarity_query = any(k in refined_query for k in ["비슷한", "유사한", "같은"])
        
        if is_expansion or is_similarity_query:
            if target_recipe_ids:
                forbidden_ids.update(target_recipe_ids)
            if context and context.explicit_titles:
                for doc_id, recipe in self.recipe_map.items():
                    clean_t = re.sub(r"\(.*?\)", "", recipe.get("title", "")).strip()
                    if clean_t in context.explicit_titles:
                        forbidden_ids.add(doc_id)
            # 질문 속에 대놓고 명시된 전통주 이름이 있다면 제외 목록에 직접 추가하여 자가 추천을 완벽 방지
            for doc_id, recipe in self.recipe_map.items():
                title = recipe.get("title", "")
                clean_t = re.sub(r"\(.*?\)", "", title).strip()
                if clean_t and clean_t in refined_query:
                    forbidden_ids.add(doc_id)
                    
        if is_negative_query:
            forbidden_ids.update({
                r_id for r_id, ingredients in self._ingredients_by_recipe_id.items()
                if any(neg in ing for ing in ingredients for neg in analysis["negative"])
            })

        # 3. 검색어 정제
        search_query = refined_query
        if is_negative_query:
            for neg in analysis["negative"]:
                search_query = search_query.replace(neg, "")
            search_query = re.sub(r"(없이|안\s*들어가는|안들어가는|안\s*들어간|안들어간|제외|빼고|말고|없는|않은|않는|넣지|알려줘|전통주|추천|부탁|방법|레시피)", "", search_query).strip()
            if not search_query: 
                search_query = refined_query
        
        if analysis.get("features"):
            search_query += " " + " ".join(analysis["features"])

        # 4. 기본 앙상블 검색 실행
        # 새로운 검색 조건이 질문에 포함되어 있다면 narrow_search를 무효화하여 앙상블 리트리버가 전체 DB를 검색하게 합니다.
        has_new_search_criteria = bool(pos_ing) or is_negative_query or bool(features)
        is_narrow_search = target_recipe_ids and len(target_recipe_ids) <= 3 and not is_expansion and not has_new_search_criteria
        
        if is_narrow_search:
            initial_docs = []
        else:
            retriever = self.get_dynamic_retriever(intent)
            search_k = 100 if (is_negative_query or intent == SoolIntent.INGREDIENT_SEARCH) else getattr(settings, "FAISS_K", 20)
            
            for r in retriever.retrievers:
                if hasattr(r, "k"): r.k = search_k
                if hasattr(r, "search_kwargs"): r.search_kwargs["k"] = search_k

            initial_docs = retriever.invoke(search_query) or []
        
        # 5. 금지 목록 필터링
        if forbidden_ids:
            initial_docs = [doc for doc in initial_docs if doc.metadata.get("recipe_id") not in forbidden_ids]
            if not target_recipe_ids and not is_narrow_search and len(initial_docs) < 10:
                safe_ids = [r["recipe_id"] for r in self._all_recipe_ids[:50] if r["recipe_id"] not in forbidden_ids]
                initial_docs = self._inject_exact_matches(initial_docs, safe_ids[:20])

        # 6. 키워드/메타 특징 보강 문서 추출 및 결합 순서 조정
        if pos_ing or features or expanded_list:
            try:
                exact_ingredient_docs = []
                if pos_ing:
                    exact_ingredient_docs = [doc for doc in self.bm25.docs if self._doc_has_any_keyword(doc, pos_ing)]
                    
                exact_feature_docs = []
                if features:
                    # 특징(초보자, 여름 등) 매칭 문서를 우선순위 상단으로 배치하기 위해 추출
                    exact_feature_docs = [doc for doc in self.bm25.docs if self._doc_has_any_keyword(doc, features)]
                    
                if forbidden_ids:
                    exact_ingredient_docs = [d for d in exact_ingredient_docs if d.metadata.get("recipe_id") not in forbidden_ids]
                    exact_feature_docs = [d for d in exact_feature_docs if d.metadata.get("recipe_id") not in forbidden_ids]
                
                # 결합 순서 조정: 특징 매핑 문서(exact_feature_docs)를 상위권(initial_docs 바로 뒤)으로 보장
                # 슬라이싱 개수를 조절하여 특정 카테고리가 독점하지 못하게 방지
                initial_docs = (
                    exact_feature_docs[:8] + 
                    exact_ingredient_docs[:8] + 
                    initial_docs
                )
            except Exception:
                pass

        # 7. 타겟 ID 필터링
        # 단순 세부조회(RECIPE_DETAIL)가 아닌 새로운 검색 조건(재료 긍정/부정, 특징)이 질문에 포함되어 있다면,
        # 이전 대화의 타겟 ID에 갇히지 않고 전체 DB에서 검색하도록 우회(Bypass)합니다.
        if target_recipe_ids and not is_expansion and not has_new_search_criteria:
            safe_targets = set(target_recipe_ids) - forbidden_ids
            filtered_initial = [doc for doc in initial_docs if doc.metadata.get("recipe_id") in safe_targets]
            if len(filtered_initial) < settings.FAISS_K:
                target_docs = self._inject_exact_matches([], list(safe_targets))
                initial_docs = filtered_initial + target_docs
            else:
                initial_docs = filtered_initial

        # 8. 중복 제거 및 리랭크 후보 추출
        initial_docs = self._unique_by_content(initial_docs)
        
        # 여러 소스에서 주입된 특징 문서들이 유실되지 않도록 CrossEncoder로 보낼 후보 수 넉넉히 확보
        rerank_k = 40  
        candidates = initial_docs[:rerank_k]

        if not candidates:
            return []

        # 9. CrossEncoder Rerank 및 차등 가중치 부여
        pairs = [[refined_query, self._compact_doc_text(doc)] for doc in candidates]
        scores = self.reranker.predict(pairs)

        for i, doc in enumerate(candidates):
            score = float(scores[i])
            boost = 0.0
            
            # 본문 내 단순 포함이 아니라 실제 search_meta/재료 캐시 기준으로 부스팅 정밀 체크
            if pos_ing and self._doc_has_any_keyword(doc, pos_ing):
                boost += 50.0
            if features and self._doc_has_any_keyword(doc, features):
                boost += 40.0  
            if expanded_list and self._doc_has_any_keyword(doc, expanded_list):
                boost += 10.0
                
            doc.metadata["rerank_score"] = score + boost

        ranked = sorted(candidates, key=lambda x: x.metadata.get("rerank_score", -10.0), reverse=True)
        
        # 10. 임계치 및 최종 반환 수 제한
        if ranked:
            max_score = ranked[0].metadata.get("rerank_score", 0)
            is_result_list_context = context and getattr(context, "context_type", None) == "RESULT_LIST"
            is_mixed_or_positive = bool(pos_ing)
            
            # 의도 분석이 모호하거나 특징 검색일 경우 장벽을 너무 높이지 않도록 조정
            if (is_negative_query or intent == SoolIntent.INGREDIENT_SEARCH or is_result_list_context or intent == SoolIntent.RECOMMEND) and not is_mixed_or_positive:
                rel_threshold = -10.0
            elif intent == SoolIntent.UNKNOWN:
                rel_threshold = max(max_score * 0.3, 0.5) # 하한선 약간 완화하여 후보 유실 방지
            elif is_mixed_or_positive:
                rel_threshold = max(max_score * 0.3, 0.1)
            else:
                rel_threshold = max(max_score * 0.2, 0.1) # 일반 매칭 임계치 완화
                
            # [연계 질문 및 유사/검색 질문 시 타겟 고정 해제]
            # 단순 세부조회나 비교 질문이 아닌 유사 질문, 추천 질문, 재료 검색 또는 새로운 검색어가 포함된 질문인 경우,
            # 기존 타겟 ID 목록을 강제로 우회 주입하지 않도록 제약 조건을 설계합니다.
            is_forcing_target = (
                target_recipe_ids 
                and not is_expansion 
                and not has_new_search_criteria 
                and not is_similarity_query
                and intent not in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH]
            )
            
            if is_forcing_target:
                ranked = [doc for doc in ranked if doc.metadata.get("rerank_score", -10.0) >= rel_threshold or doc.metadata.get("recipe_id") in target_recipe_ids]
            else:
                ranked = [doc for doc in ranked if doc.metadata.get("rerank_score", -10.0) >= rel_threshold]

        if pos_ing and (not is_forcing_target or intent == SoolIntent.INGREDIENT_SEARCH):
            ranked = [doc for doc in ranked if self._doc_has_any_keyword(doc, pos_ing)]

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
            title = doc.metadata.get("title", "제목 없음")
            source = doc.metadata.get("source", "출처 미상")
            recipe_id = doc.metadata.get("recipe_id")

            # recipe_map에서 trs_text(원문 해석본)와 index_text(구조화 수치 요약) 모두 가져옴
            trs_text = ""
            index_text = ""
            if recipe_id and recipe_id in self.recipe_map:
                raw_text = self.recipe_map[recipe_id].get("raw_text", {})
                trs_text = raw_text.get("trs_text", "").strip()
                index_text = raw_text.get("index_text", "").strip()

            # 본문: trs_text 우선, 없으면 page_content(임베딩용 청크) fallback
            if trs_text:
                main_content = trs_text[:max_chars_per_doc]
            else:
                main_content = doc.page_content.strip()[:max_chars_per_doc]

            # index_text는 재료량·발효일 등 수치 계산에 필수. 항상 핵심 요약으로 앞에 배치.
            if index_text:
                content = f"[{title} 재료·수치 요약]\n{index_text}\n\n[원문 해석본]\n{main_content}"
            else:
                content = main_content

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

    def _inject_exact_matches(self, initial_docs: list, target_recipe_ids: list[str] | None):
        """매핑된 recipe_id를 미리 구성된 인덱스에서 직접 꺼내어 맨 앞에 주입함."""
        if not target_recipe_ids:
            return initial_docs

        injected = []
        for r_id in target_recipe_ids:
            injected.extend(self._docs_by_recipe_id.get(r_id, []))

        return injected[:10] + initial_docs if injected else initial_docs

    def _apply_negative_filter(self, docs: list, excluded_ingredients: list[str]) -> list:
        """제외할 재료가 포함된 문서를 결과에서 제거함. 메타데이터와 본문을 모두 체크함."""
        if not excluded_ingredients:
            return docs

        filtered = []
        for doc in docs:
            # 1. 본문 텍스트(page_content) 내 키워드 포함 여부 체크
            content = doc.page_content
            if any(neg in content for neg in excluded_ingredients):
                continue

            # 2. 메타데이터(ingredients_flat) 체크
            recipe_id = doc.metadata.get("recipe_id")
            if recipe_id and recipe_id in self._ingredients_by_recipe_id:
                real_ingredients = self._ingredients_by_recipe_id[recipe_id]
                if any(any(ex in ing for ing in real_ingredients) for ex in excluded_ingredients):
                    continue
            
            filtered.append(doc)
        return filtered


    def _doc_has_any_keyword(self, doc, keyword_boosts: list[str]):
        """문서의 재료 목록, 본문, 또는 search_meta 카테고리/피처에 추출 키워드가 포함되어 있는지 확인함."""
        recipe_id = doc.metadata.get("recipe_id")
        content = doc.page_content
        
        for kb in keyword_boosts:
            # 1. 본문(page_content)에서 확인
            if kb in content:
                return True
            
            # 2. 실제 재료 목록(ingredients_flat)에서 확인
            if recipe_id and recipe_id in self._ingredients_by_recipe_id:
                real_ingredients = self._ingredients_by_recipe_id[recipe_id]
                if any(kb in ing for ing in real_ingredients):
                    return True
            # search_meta 이용한 검색로직 
            # 3. search_meta의 카테고리 및 facets에서 확인
            if recipe_id and recipe_id in self.recipe_map:
                recipe = self.recipe_map[recipe_id]
                search_meta = recipe.get("search_meta", {})
                if search_meta:
                    # categories list 확인 
                    categories = search_meta.get("categories", [])
                    if any(kb in cat for cat in categories):
                        return True
                    
                    # facets dict 값 확인
                    facets = search_meta.get("facets", {})
                    if any(kb in str(val) for val in facets.values() if val):
                        return True
                        
        return False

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

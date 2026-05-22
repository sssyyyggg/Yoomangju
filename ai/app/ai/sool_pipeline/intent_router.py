"""제목, 출처, 명령어 빠른 매칭용 룰 기반 및 오토마톤 하이브리드 라우터."""

import re
import ahocorasick
from app.ai.sool_pipeline.types import RouteResult, SoolIntent


class SoolRouter:
    def __init__(self, recipe_titles: list[str], sources: list[str], semantic_router=None, mapping_data: dict = None, automaton: ahocorasick.Automaton = None):
        self.recipe_titles = [t for t in recipe_titles if t]
        self.sources = [s for s in sources if s]
        self.semantic_router = semantic_router
        self.mapping_data = mapping_data or {}

        # _base_name 결과 미리 캐싱.
        all_candidates = self.recipe_titles + self.sources
        self._base_cache: dict[str, str] = {
            v: re.sub(r"\(.*?\)", "", v).strip() for v in all_candidates
        }
        
        # 외부 공유용 오토마톤이 주입되면 사용하고, 없으면 자체 빌드 
        if automaton is not None:
            self.automaton = automaton
        else:
            self.automaton = ahocorasick.Automaton()
            for original, clean in self._base_cache.items():
                if original in self.recipe_titles:
                    self.automaton.add_word(clean, ("TITLE", original))
                if original in self.sources:
                    self.automaton.add_word(clean, ("SOURCE", original))
            self.automaton.make_automaton()
        
        # 매핑 데이터의 모든 유의어를 평탄화하여 추천/특징 키워드로 활용 
        self._mapping_keywords = []
        for category, mappings in self.mapping_data.items():
            for key, syns in mappings.items():
                self._mapping_keywords.append(key)
                if isinstance(syns, list):
                    self._mapping_keywords.extend(syns)
                elif isinstance(syns, dict):
                    for sub_syns in syns.values():
                        self._mapping_keywords.extend(sub_syns)
        self._mapping_keywords = list(set(self._mapping_keywords))

    def route(
        self,
        query: str,
        session = None,
        is_followup: bool = False,
        use_semantic: bool = True
    ) -> RouteResult:
        """질문의 의도를 분류함. (RULE-BASED + SEMANTIC + AUTOMATON)"""
        q_no_space = re.sub(r"\s+", "", query)
        
        found_titles = self._find_matches_fast(query, "TITLE")
        found_sources = self._find_matches_fast(query, "SOURCE")
        actual_titles = found_titles 

        # 룰 키워드 매칭용 clean_query 생성 (매칭된 술 이름 제거하여 오해 차단)
        clean_query = query
        for t in actual_titles:
            clean_query = clean_query.replace(t, "")

        # 0. 다른 책/문헌/레시피 요청 패턴 (이전 맥락의 술이 있고, 다른 책/문헌 등을 원할 때 목록으로 회귀)
        if session and getattr(session, "current_title", None):
            if "다른" in query and any(k in query for k in ["책", "문헌", "출처", "레시피", "것", "거", "정보"]):
                return RouteResult(
                    intent=SoolIntent.SIMPLE_LOOKUP,
                    confidence=0.99,
                    target_title=session.current_title,
                    found_titles=[session.current_title],
                    router_type="rule"
                )

        # 0. 인사 및 도움말 (GREETING / HELP)
        if any(k in q_no_space for k in ["안녕", "하이", "반가워", "누구", "이름", "뭐하는"]):
            return RouteResult(intent=SoolIntent.GREETING, confidence=0.99)
            
        if any(k in q_no_space for k in ["도움", "도와줘", "기능", "뭐물어", "사용법"]):
            return RouteResult(intent=SoolIntent.HELP, confidence=0.99)

        if self.is_out_of_domain(q_no_space, found_titles):
            return RouteResult(intent=SoolIntent.OUT_OF_DOMAIN, confidence=0.95, found_titles=found_titles)

        # 점수제 인텐트 분류 (Scoring System)
        scores = {
            SoolIntent.INGREDIENT_SEARCH: 0,
            SoolIntent.RECOMMEND: 0,
            SoolIntent.RECIPE_DETAIL: 0,
            SoolIntent.COMPARE: 0
        }

        # 1. 재료 검색 (INGREDIENT_SEARCH)
        ing_markers = [
            r"안\s*들어", r"제외", r"빼고", r"말고", r"없는", r"않은", r"넣지", r"못\s*먹", r"빼줘",
            r"들어간", r"들어가는", r"넣은", r"포함된", r"함유",
            r"(?<!도수)(?<!도수가\s)(?<!알코올)(?<!알콜)(?<!알코올이\s)적은",
            r"(?<!도수)(?<!도수가\s)(?<!알코올)(?<!알콜)(?<!알코올이\s)적게",
            r"(?<!도수)(?<!도수가\s)(?<!알코올)(?<!알콜)(?<!알코올이\s)많은",
            r"(?<!도수)(?<!도수가\s)(?<!알코올)(?<!알콜)(?<!알코올이\s)많게",
            r"(?<!도수)(?<!도수의\s)(?<!알코올)(?<!알콜)(?<!알코올의\s)함량",
            r"(?<!도수)(?<!도수의\s)(?<!알코올)(?<!알콜)(?<!알코올의\s)함유량"
        ]
        for marker in ing_markers:
            if re.search(marker, clean_query):
                scores[SoolIntent.INGREDIENT_SEARCH] += 15
        
        # 2. 추천 (RECOMMEND)
        if re.search(r"추천|어울|좋은|페어링|마시기\s*좋은", clean_query):
            scores[SoolIntent.RECOMMEND] += 15
            
        # 3. 상세 정보 (RECIPE_DETAIL)
        if re.search(r"방법|제조법|과정|순서|단계|비율|시간|며칠|오래|걸려|걸리|온도|습도|숙성|발효|도수|재료|성분|출처|맛|향|안주|특징|유통기한|보관|제조|빚는", clean_query):
            scores[SoolIntent.RECIPE_DETAIL] += 15
            
        # 4. 비교 (COMPARE) 
        unique_bases = list(set(self._base_cache[t] for t in actual_titles))
        if re.search(r"비교|차이|다른|다르|달라|다름|공통|보다|둘\s*중|\b더\s+(?!찾|알|보|추|있|해|주|드|넣|제|빼|가|나)|가장|제일|최고|최단|최저|최대|최다", clean_query) or len(unique_bases) >= 2:
            scores[SoolIntent.COMPARE] += 15  
            # 연계 질문이면서 명확한 비교 어휘가 있으면 확실한 부스트 적용
            if is_followup and re.search(r"비교|차이|다른|다르|달라|다름|보다|둘\s*중|\b더\s+(?!찾|알|보|추|있|해|주|드|넣|제|빼|가|나)|가장|제일|최고|최단|최저|최대|최다", clean_query):
                scores[SoolIntent.COMPARE] += 50

        best_intent = max(scores, key=scores.get)
        max_score = scores[best_intent]

        # 단일 레시피 감지 시의 예외 휴리스틱 로직 처리
        if len(unique_bases) == 1:
            base_title = unique_bases[0]
            
            # 이 술 이름(base_title)을 가진 레시피가 여러 출처(문헌)에 존재하는지 판별
            matching_recipes = [t for t in self.recipe_titles if self._base_cache.get(t) == base_title]
            
            # 현재 활성화된 세션의 레시피 맥락이 이 술(base_title)과 일치하는지 판별
            is_same_context = False
            if session and getattr(session, "current_title", None) == base_title and getattr(session, "current_recipe_id", None):
                is_same_context = True
                
            # 여러 출처에 존재하면서 명시적인 출처(문헌)가 언급되지 않았고, 이전 활성 맥락과 다른 새 질문인 경우:
            # 우선적으로 SIMPLE_LOOKUP을 유도하여 출처 선택 메뉴가 제공되도록 우회 조치함
            if len(matching_recipes) >= 2 and len(found_sources) == 0 and not is_same_context and not is_followup:
                return RouteResult(
                    intent=SoolIntent.SIMPLE_LOOKUP,
                    confidence=0.99,
                    target_title=base_title,
                    found_titles=found_titles,
                    found_sources=found_sources,
                    router_type="RULE"
                )
            
            # 1. 질문에서 술 이름을 제외한 나머지 텍스트에서 재료 검색 마커를 감지함
            clean_query = query.replace(base_title, "")
            ingredient_search_markers = r"(없는|말고|제외|들어간|넣은|포함|섞은)"
            if re.search(ingredient_search_markers, clean_query):
                scores[SoolIntent.INGREDIENT_SEARCH] += 15
                
            else:
                # 2. 재료 제외 마커가 없는 순수 단일 레시피 조회 시
                search_markers = ["알려줘", "설명", "검색", "레시피", "정보", "찾아줘", "어떻게", "뭐야", "뭐임", "상세"]
                if max_score <= 10:
                    if q_no_space == base_title or any(m in query for m in search_markers):
                        return RouteResult(
                            intent=SoolIntent.SIMPLE_LOOKUP,
                            confidence=0.98,
                            target_title=base_title,
                            target_source=found_sources[0] if found_sources else None,
                            found_titles=found_titles,
                            found_sources=found_sources,
                            router_type="RULE"
                        )
                
            # 연계 질문이 아니고 마커 점수가 아예 없을 때만 SIMPLE_LOOKUP 
            if max_score == 0 and not is_followup:
                return RouteResult(
                    intent=SoolIntent.SIMPLE_LOOKUP,
                    confidence=0.95,
                    target_title=base_title,
                    target_source=found_sources[0] if found_sources else None,
                    found_titles=found_titles,
                    found_sources=found_sources,
                    router_type="RULE"
                )            
            # 연계 질문인데 마커가 부족한 경우 (강제로 상세나 비교로 유도)
            if is_followup and max_score == 0:
                best_intent = SoolIntent.COMPARE if re.search(r"(보다|더|중)", query) else SoolIntent.RECIPE_DETAIL
                max_score = 10
            
            # 점수가 있더라도 낮으면 상세 정보로 유도
            if max_score <= 10 and best_intent not in [SoolIntent.COMPARE, SoolIntent.INGREDIENT_SEARCH]:
                return RouteResult(
                    intent=SoolIntent.RECIPE_DETAIL,
                    confidence=0.90,
                    target_title=base_title,
                    found_titles=found_titles,
                    router_type="RULE"
                )

        # 최종 의도 결정 분기
        # 1. 룰 엔진 확신 조건 (15점 이상)
        if max_score >= 15:
            return RouteResult(
                intent=best_intent,
                confidence=0.90,
                target_title=unique_bases[0] if len(unique_bases) == 1 else None,
                target_source=found_sources[0] if found_sources else None,
                found_titles=found_titles,
                found_sources=found_sources,
                router_type="RULE"
            )

        # 2. 애매하면 시멘틱 임베딩 라우터에게 백업 요청
        if use_semantic and self.semantic_router:
            semantic_res = self.semantic_router.route(query)
            if semantic_res.intent != SoolIntent.UNKNOWN:
                semantic_res.found_titles = found_titles
                semantic_res.found_sources = found_sources
                semantic_res.target_title = unique_bases[0] if len(unique_bases) == 1 else None
                semantic_res.target_source = found_sources[0] if found_sources else None
                return semantic_res

        # 3. [1단계 방어선] 시멘틱도 실패했으나, 연계 질문(is_followup)인 경우 구제 금융
        # 유저가 맥락 속에서 지시어(그럼, 그중 등)와 함께 의도를 던진 것이므로 강제 인텐트 배정
        if is_followup and max_score == 0:
            if re.search(r"(추천|찾아|제품|비슷|좋은|입문|뭐가|뭘|어떤)", query):
                return RouteResult(
                    intent=SoolIntent.RECOMMEND, 
                    confidence=0.75, 
                    target_title=unique_bases[0] if len(unique_bases) == 1 else None,
                    target_source=found_sources[0] if found_sources else None,
                    found_titles=found_titles, 
                    found_sources=found_sources, 
                    router_type="RULE"
                )
            if re.search(r"(비교|차이|달라|다름|보다|더|어느|어디가)", query):
                return RouteResult(
                    intent=SoolIntent.COMPARE, 
                    confidence=0.75, 
                    target_title=unique_bases[0] if len(unique_bases) == 1 else None,
                    target_source=found_sources[0] if found_sources else None,
                    found_titles=found_titles, 
                    found_sources=found_sources, 
                    router_type="RULE"
                )
            return RouteResult(
                intent=SoolIntent.RECIPE_DETAIL, 
                confidence=0.75, 
                target_title=unique_bases[0] if len(unique_bases) == 1 else None,
                target_source=found_sources[0] if found_sources else None,
                found_titles=found_titles, 
                found_sources=found_sources, 
                router_type="RULE"
            )

        # 4. 시멘틱도 모르면 룰 엔진 차선책 채택
        if max_score > 0:
            return RouteResult(
                intent=best_intent,
                confidence=0.6,
                target_title=unique_bases[0] if len(unique_bases) == 1 else None,
                target_source=found_sources[0] if found_sources else None,
                found_titles=found_titles,
                found_sources=found_sources,
                router_type="RULE"
            )

        # 4. 최종 방어선
        return RouteResult(
            SoolIntent.UNKNOWN,
            0.1,
            target_title=unique_bases[0] if len(unique_bases) == 1 else None,
            target_source=found_sources[0] if found_sources else None,
            found_titles=found_titles,
            found_sources=found_sources,
            router_type="RULE"
        )

    def is_out_of_domain(self, q: str, found_titles: list[str] | None = None):
        if found_titles:
            return False
        ood_keywords = ["주식", "코딩", "야구", "축구", "영화", "수학", "영어 번역", "파이썬", "코드", "날씨","게임"]
        return any(k in q for k in ood_keywords)

    def _find_matches_fast(self, query: str, target_type: str) -> list[str]:
        """Aho-Corasick 오토마톤 트리를 통해 단 1회 스캔으로 부분 일치 단어 포착"""
        found = []
        for end_index, (item_type, original_value) in self.automaton.iter(query):
            if item_type == target_type:
                base = self._base_cache.get(original_value)
                if not base:
                    continue
                
                # 3글자 이상은 포함 여부 즉시 허용
                if len(base) >= 3:
                    if original_value not in found:
                        found.append(original_value)
                # 1~2글자 단문은 조사 바운더리 체크로 오매칭 차단
                else:
                    pattern = rf"(?:^|\s){re.escape(base)}(?:$|\s|[은는이가을를의도만요])"
                    if re.search(pattern, query) and original_value not in found:
                        found.append(original_value)

        # 중복 포함 서브스트링 정제 로직 
        filtered = []
        for value in found:
            base = self._base_cache.get(value)
            is_sub = any(
                value != other
                and base in (self._base_cache.get(other) or "")
                and len(base) < len(self._base_cache.get(other) or "")
                for other in found
            )
            if not is_sub:
                filtered.append(value)
        return filtered
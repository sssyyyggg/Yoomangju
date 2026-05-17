"""제목, 출처, 명령어 빠른 매칭용 룰 기반 라우터."""

import re
from app.ai.sool_pipeline.types import RouteResult, SoolIntent


class SoolRouter:
    def __init__(self, recipe_titles: list[str], sources: list[str], semantic_router=None, mapping_data: dict = None):
        self.recipe_titles = [t for t in recipe_titles if t]
        self.sources = [s for s in sources if s]
        self.semantic_router = semantic_router
        self.mapping_data = mapping_data or {}

        # _base_name 결과 미리 캐싱. _find_matches 시 매 요청 re.sub() 반복 제거용.
        all_candidates = self.recipe_titles + self.sources
        self._base_cache: dict[str, str] = {
            v: re.sub(r"\(.*?\)", "", v).strip() for v in all_candidates
        }
        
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
        """질문의 의도를 분류함. (RULE-BASED + SEMANTIC)"""
        q_no_space = re.sub(r"\s+", "", query)
        found_titles = self._find_matches(query, self.recipe_titles)
        found_sources = self._find_matches(query, self.sources)
        actual_titles = found_titles # 별칭 매핑 전 원본 이름

        # 0. 인사 및 도움말 (GREETING / HELP)
        if any(k in q_no_space for k in ["안녕", "하이", "반가워", "누구", "이름", "뭐하는"]):
            return RouteResult(intent=SoolIntent.GREETING, confidence=0.99)
            
        if any(k in q_no_space for k in ["도움", "도와줘", "기능", "질문", "어떻게", "뭐물어", "사용법", "방법"]):
            return RouteResult(intent=SoolIntent.HELP, confidence=0.99)

        if self.is_out_of_domain(q_no_space, found_titles):
            return RouteResult(intent=SoolIntent.OUT_OF_DOMAIN, confidence=0.95, found_titles=found_titles)

        # [개선] 점수제 인텐트 분류 (Scoring System)
        scores = {
            SoolIntent.INGREDIENT_SEARCH: 0,
            SoolIntent.RECOMMEND: 0,
            SoolIntent.RECIPE_DETAIL: 0,
            SoolIntent.COMPARE: 0
        }

        # 1. 재료 검색 (INGREDIENT_SEARCH)
        ing_markers = [
            r"안\s*들어", r"제외", r"빼고", r"말고", r"없는", r"않은", r"넣지", r"못\s*먹", r"빼줘",
            r"들어간", r"들어가는", r"넣은", r"포함된", r"함유", r"재료"  
        ]
        for marker in ing_markers:
            if re.search(marker, query):
                scores[SoolIntent.INGREDIENT_SEARCH] += 10
        
        # 2. 추천 (RECOMMEND) - 명확한 탐색성 키워드
        if re.search(r"추천|어울", query):
            scores[SoolIntent.RECOMMEND] += 10
            
        # 3. 상세 정보 (RECIPE_DETAIL) - 핵심 정보 구조 키워드
        if re.search(r"방법|제조법|과정|순서|단계|비율|시간|며칠|오래|걸려", query):
            scores[SoolIntent.RECIPE_DETAIL] += 10
            
        # 4. 비교 (COMPARE) - 명확한 비교 어휘
        unique_bases = list(set(self._base_cache[t] for t in actual_titles))
        if re.search(r"비교|차이|다른|다르|달라|다름|비슷|공통|보다|더|둘\s*중", query) or len(unique_bases) >= 2:
            scores[SoolIntent.COMPARE] += 10
            # [개선] 연계 질문이면서 확실한 비교/차이 마커가 있으면 강제 부스트
            if is_followup and re.search(r"비교|차이|다른|다르|달라|다름|비슷|보다|둘\s*중|더", query):
                scores[SoolIntent.COMPARE] += 50

        best_intent = max(scores, key=scores.get)
        max_score = scores[best_intent]

        if len(unique_bases) == 1:
            base_title = unique_bases[0]
            # 다른 마커 점수가 낮을 때(명확한 의도가 없을 때)만 타이틀 기반 강제 매칭 발동
            if max_score < 10:
                search_markers = ["알려줘", "검색", "레시피", "정보", "찾아줘", "어떻게", "뭐야", "뭐임"]
                if q_no_space == base_title or any(q_no_space == f"{base_title}{m}" for m in search_markers):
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
                best_intent = SoolIntent.COMPARE if ("보다" in query or "더" in query or "둘 중" in query) else SoolIntent.RECIPE_DETAIL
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

        # 일반 라우팅 결정
        # 1. 룰 엔진이 매우 확신하는 경우 (20점 이상)
        if max_score >= 20:
            return RouteResult(
                intent=best_intent,
                confidence=0.90,
                found_titles=found_titles,
                found_sources=found_sources,
                router_type="RULE"
            )

        # 2. 점수가 낮으면(20점 미만) 시멘틱 라우터에게 물어봄
        if use_semantic and self.semantic_router:
            semantic_res = self.semantic_router.route(query)
            # 시멘틱 라우터가 답을 알면 그 결과를 우선 채택
            if semantic_res.intent != SoolIntent.UNKNOWN:
                semantic_res.found_titles = found_titles
                semantic_res.found_sources = found_sources
                return semantic_res

        # 3. 시멘틱도 모른다면 룰 엔진의 차선책 사용 (점수가 0보다 크면)
        if max_score > 0:
            return RouteResult(
                intent=best_intent,
                confidence=0.6, # 낮은 확신도
                found_titles=found_titles,
                found_sources=found_sources,
                router_type="RULE"
            )

        # 4. 최후의 수단 UNKNOWN
        return RouteResult(
            SoolIntent.UNKNOWN,
            0.1,
            found_titles=found_titles,
            found_sources=found_sources,
            router_type="RULE"
        )

    def is_out_of_domain(self, q: str, found_titles: list[str] | None = None):
        if found_titles:
            return False

        ood_keywords = ["주식", "코딩", "야구", "축구", "영화", "수학", "영어 번역","코딩","파이썬","코드","날씨"]
        return any(k in q for k in ood_keywords)

    def _find_matches(self, query: str, candidates: list[str]) -> list[str]:
        found = []
        for value in candidates:
            base = self._base_cache.get(value) or self._base_name(value)
            if not base:
                continue

            # 3글자 이상은 관대하게 매칭 (포함 여부 체크)
            if len(base) >= 3:
                if base in query and value not in found:
                    found.append(value)
            # 1-2글자는 엄격하게 매칭 (단독 단어이거나 뒤에 조사가 붙은 경우만)
            else:
                pattern = rf"(?:^|\s){re.escape(base)}(?:$|\s|[은는이가을를의도만])"
                if re.search(pattern, query) and value not in found:
                    found.append(value)

        filtered = []
        for value in found:
            base = self._base_cache.get(value) or self._base_name(value)
            is_sub = any(
                value != other
                and base in (self._base_cache.get(other) or self._base_name(other))
                and len(base) < len(self._base_cache.get(other) or self._base_name(other))
                for other in found
            )
            if not is_sub:
                filtered.append(value)
        return filtered

    @staticmethod
    def _base_name(value: str) -> str:
        return re.sub(r"\(.*?\)", "", value).strip()

"""제목, 출처, 명령어 빠른 매칭용 룰 기반 라우터."""

import re
from app.ai.sool_pipeline.types import RouteResult, SoolIntent


class SoolRouter:
    def __init__(self, recipe_titles: list[str], sources: list[str], semantic_router=None):
        self.recipe_titles = [t for t in recipe_titles if t]
        self.sources = [s for s in sources if s]
        self.semantic_router = semantic_router

        # _base_name 결과 미리 캐싱. _find_matches 시 매 요청 re.sub() 반복 제거용.
        all_candidates = self.recipe_titles + self.sources
        self._base_cache: dict[str, str] = {
            v: re.sub(r"\(.*?\)", "", v).strip() for v in all_candidates
        }

    def route(self, query: str, session=None, use_semantic: bool = True) -> RouteResult:
        q = query.replace(" ", "")
        
        # 0. 인사 및 도움말 (GREETING / HELP)
        if any(k in q for k in ["안녕", "하이", "반가워", "누구", "이름", "뭐하는"]):
            return RouteResult(intent=SoolIntent.GREETING, confidence=0.99)
            
        if any(k in q for k in ["도움", "도와줘", "기능", "질문", "어떻게", "뭐물어", "사용법", "방법"]):
            return RouteResult(intent=SoolIntent.HELP, confidence=0.99)

        # 타이틀 및 출처 추출
        found_titles = self._find_matches(query, self.recipe_titles)
        found_sources = self._find_matches(query, self.sources)
        actual_titles = [t for t in found_titles if t not in found_sources]

        # 도메인 외 질문 (OUT_OF_DOMAIN)
        if self.is_out_of_domain(q, found_titles):
            return RouteResult(intent=SoolIntent.OUT_OF_DOMAIN, confidence=0.95, found_titles=found_titles)

        # 의도 판별 키워드
        has_compare = any(k in q for k in ["비교", "차이", "다른", "다르", "공통점"])
        has_recommend = any(k in q for k in ["추천", "맛", "향", "뭐가", "어떤", "뭐있", "알려줘", "좁혀", "골라", "필터", "정렬"])
        has_detail = any(k in q for k in ["특징", "과정", "이유", "상세", "비율", "기간", "방법", "제조법", "설명", "계절", "양조장", "어울리는"])

        # 1. 비교 질문 (COMPARE)
        if has_compare or len(actual_titles) >= 2:
            return RouteResult(
                intent=SoolIntent.COMPARE,
                confidence=0.99,
                found_titles=found_titles,
                found_sources=found_sources,
            )

        # 2. 상세 정보 / 단순 조회 (RECIPE_DETAIL / SIMPLE_LOOKUP)
        if len(actual_titles) == 1:
            # [보완] "추천", "필터링" 등 검색/범위 축소 의도가 명확하면 상세 정보가 아닌 추천 검색으로 유도
            hard_keywords = [
                "맛", "향", "어때", "비교", "차이", "특징", "이유", "상세", "제조법", "과정", 
                "계절", "양조장", "어울리는", "추천", "알려줘", "뭐있", "뭐가", "좁혀", "골라", "필터", "정렬"
            ]
            has_hard_request = any(k in q for k in hard_keywords)
            
            if not has_hard_request:
                return RouteResult(
                    intent=SoolIntent.SIMPLE_LOOKUP,
                    confidence=0.95,
                    target_title=actual_titles[0],
                    target_source=found_sources[0] if found_sources else None,
                    found_titles=found_titles,
                    found_sources=found_sources,
                )
            # 무거운 키워드가 있으면 리턴 없이 통과하여 시멘틱 라우터로 넘김

        # 3. 재료 필터 검색 (INGREDIENT_SEARCH)
        neg_markers = ["안들어", "안든", "제외", "빼고", "말고", "없는", "않은", "넣지", "못먹"]
        if any(m in q for m in neg_markers):
            return RouteResult(
                intent=SoolIntent.INGREDIENT_SEARCH,
                confidence=0.95,
                found_titles=found_titles,
                found_sources=found_sources,
            )

        # 4. 추천 질문 (RECOMMEND)
        if has_recommend and not actual_titles:
            return RouteResult(
                intent=SoolIntent.RECOMMEND,
                confidence=0.90,
                found_titles=found_titles,
                found_sources=found_sources,
            )

        # 5. 시멘틱 라우터 폴백
        if use_semantic and self.semantic_router:
            semantic = self.semantic_router.route(query)
            semantic.found_titles = found_titles
            semantic.found_sources = found_sources
            return semantic

        return RouteResult(
            SoolIntent.UNKNOWN,
            0.1,
            found_titles=found_titles,
            found_sources=found_sources,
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
                # \b(경계)를 쓰고 싶지만 한글 특성상 조사 매칭을 위해 직접 패턴 정의
                # 앞: 시작이거나 공백 / 뒤: 끝이거나 공백 혹은 조사(은,는,이,가,를,의,도,만...)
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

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
        q = query.strip().lower()

        if q in ["안녕", "안녕하세요", "hi", "hello"]:
            return RouteResult(SoolIntent.GREETING, 1.0)

        if q in ["도움말", "help", "뭐 물어볼 수 있어", "사용법"]:
            return RouteResult(SoolIntent.HELP, 1.0)

        found_titles = self._find_matches(query, self.recipe_titles)
        found_sources = self._find_matches(query, self.sources)

        source_bases = {self._base_name(s) for s in found_sources}
        actual_titles = [
            t for t in found_titles
            if self._base_name(t) not in source_bases
        ] or found_titles

        if self.is_out_of_domain(q, found_titles):
            return RouteResult(
                SoolIntent.OUT_OF_DOMAIN,
                0.95,
                found_titles=found_titles,
                found_sources=found_sources,
            )

        # 의도 판별용 키워드 정의
        compare_keywords = ["비교", "차이", "다른", "다르", "공통점"]
        recommend_keywords = ["추천", "추천해", "맛", "향", "알려줘", "뭐가", "어떤", "뭐있"]
        detail_keywords = ["특징", "과정", "이유", "상세", "비율", "기간", "방법", "제조법", "설명", "출처"]
        
        has_compare = any(k in q or k in query for k in compare_keywords)
        has_recommend = any(k in q or k in query for k in recommend_keywords)
        has_detail = any(k in q or k in query for k in detail_keywords)

        # 0. 최우선 재료 필터 검색 (INGREDIENT_SEARCH)
        neg_markers = ["안 들어", "안들어", "안 든", "안든", "제외", "빼고", "말고", "없는", "않은", "넣지", "못 먹"]
        if any(m in q for m in neg_markers):
            return RouteResult(
                intent=SoolIntent.INGREDIENT_SEARCH,
                confidence=0.95,
                found_titles=found_titles,
                found_sources=found_sources,
            )

        pos_markers = ["들어간", "들어가는", "들어가", "넣은", "넣는", "포함된", "포함한", "있나", "있니"]
        if any(m in q for m in pos_markers) and not actual_titles:
            return RouteResult(
                intent=SoolIntent.INGREDIENT_SEARCH,
                confidence=0.90,
                found_titles=found_titles,
                found_sources=found_sources,
            )

        # 1. 비교 질문 (COMPARE)
        if has_compare or (len(actual_titles) >= 2 and (has_recommend or has_detail)):
            return RouteResult(
                intent=SoolIntent.COMPARE,
                confidence=0.99,
                found_titles=found_titles,
                found_sources=found_sources,
            )

        # 2. 상세 정보 질문 
        if len(actual_titles) == 1:
            hard_keywords = ["맛", "향", "어때", "비교", "차이", "특징", "이유", "상세"]
            has_hard_request = any(k in q for k in hard_keywords)
            
            # 명시적인 상세 키워드가 없다면 SIMPLE_LOOKUP으로 즉시 반환
            if not has_hard_request:
                return RouteResult(
                    intent=SoolIntent.SIMPLE_LOOKUP,
                    confidence=0.95,
                    target_title=actual_titles[0],
                    target_source=found_sources[0] if found_sources else None,
                    found_titles=found_titles,
                    found_sources=found_sources,
                )

        # 3. 추천 질문 (RECOMMEND) - 키워드가 있고 술 이름이 없는 경우 즉시 반환
        if has_recommend and not actual_titles:
            return RouteResult(
                intent=SoolIntent.RECOMMEND,
                confidence=0.90,
                found_titles=found_titles,
                found_sources=found_sources,
            )

        if use_semantic and self.semantic_router:
            semantic = self.semantic_router.route(query)
            semantic.found_titles = found_titles
            semantic.found_sources = found_sources
            return semantic

        return RouteResult(
            SoolIntent.UNKNOWN,
            0.0,
            found_titles=found_titles,
            found_sources=found_sources,
        )

    def is_out_of_domain(self, q: str, found_titles: list[str] | None = None):
        if found_titles:
            return False

        ood_keywords = ["주식", "코딩", "야구", "축구", "영화", "수학", "영어 번역"]
        return any(k in q for k in ood_keywords)

    def _find_matches(self, query: str, candidates: list[str]) -> list[str]:
        found = []
        for value in candidates:
            base = self._base_cache.get(value) or self._base_name(value)
            if base and base in query and value not in found:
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

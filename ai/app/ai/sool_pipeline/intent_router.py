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

        complex_keywords = ["차이", "비교", "다른", "다르", "추천", "어떻게", "뭐가", "특징", "이유", "뭐", "무엇"]
        is_complex = any(k in query for k in complex_keywords)

        compare_keywords = ["비교", "차이", "다른", "다르"]
        has_compare_keyword = any(k in query for k in compare_keywords)

        if (has_compare_keyword
            or (len(actual_titles) >= 2 and is_complex)
            or (len(found_sources) >= 2 and actual_titles and is_complex)):
            return RouteResult(
                intent=SoolIntent.COMPARE,
                confidence=0.99,
                found_titles=found_titles,
                found_sources=found_sources,
            )

        if len(actual_titles) == 1 and found_sources and not is_complex:
            return RouteResult(
                SoolIntent.SIMPLE_LOOKUP,
                0.98,
                target_title=actual_titles[0],
                target_source=found_sources[0],
                found_titles=found_titles,
                found_sources=found_sources,
            )

        if len(actual_titles) == 1 and len(query) < 20 and not is_complex:
            return RouteResult(
                SoolIntent.SIMPLE_LOOKUP,
                0.95,
                target_title=actual_titles[0],
                target_source=found_sources[0] if found_sources else None,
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
            if self._matches_candidate(query, base) and value not in found:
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

    @staticmethod
    def _matches_candidate(query: str, base: str) -> bool:
        if not base:
            return False
        if len(base) == 1:
            pattern = rf"(?<![가-힣A-Za-z0-9]){re.escape(base)}(?![가-힣A-Za-z0-9])"
            return re.search(pattern, query) is not None
        return base in query

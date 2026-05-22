"""
직접 조회와 중복 문헌 선택 처리.

담당 역할:
- 원본 레시피 문서에서 정확한 제목 직접 조회
- 문헌 중복 시 선택 대기 상태 관리
- 선택 처리 흐름을 일반 질문 해석과 분리

하지 않는 일:
- 의미 기반 또는 구조 기반 질문 해석
- 검색 및 리랭크 실행
- 답변 템플릿 생성
"""

import re


class DirectLookupServiceV2:
    def __init__(self, raw_data: list[dict]):
        self.raw_data = raw_data
        self.recipes_by_title: dict[str, list[dict]] = {}
        self.recipes_by_source: dict[str, list[dict]] = {}
        self.recipes_by_id: dict[str, dict] = {}
        for recipe in raw_data:
            title = recipe.get("title")
            if title:
                self.recipes_by_title.setdefault(title, []).append(recipe)
            source = recipe.get("source") or recipe.get("book_name")
            if source:
                self.recipes_by_source.setdefault(source, []).append(recipe)
            recipe_id = recipe.get("recipe_id")
            if recipe_id:
                self.recipes_by_id[str(recipe_id)] = recipe

    def lookup(self, session, title: str | None = None, source=None):
        if title:
            return self._lookup_by_title(session, title=title, source=source)
        if source:
            return self._lookup_by_source(session, source=source)
        return None, None, None

    def _lookup_by_title(self, session, title: str, source=None):
        matched = self.recipes_by_title.get(title, [])
        if not matched:
            matched = self._fuzzy_title_matches(title)

        if source:
            if isinstance(source, str):
                source = [source]
            specific = [
                recipe
                for recipe in matched
                if (recipe.get("source") or recipe.get("book_name")) in source
            ]
            if specific:
                return specific[0], None, self._lookup_meta(title, specific[0], matched)

        if len(matched) > 1:
            session.last_action = "WAITING_FOR_SELECTION"
            session.pending_results = [self._selection_payload(recipe) for recipe in matched]
            options = [
                f"{idx + 1}. {recipe.get('source') or recipe.get('book_name') or '출처 미상'}"
                for idx, recipe in enumerate(session.pending_results)
            ]
            message = (
                f"'{title}' 레시피가 {len(matched)}개 있습니다. "
                f"번호를 골라주세요. 취소하려면 '취소'를 입력하세요.\n"
                + "\n".join(options)
            )
            return None, message, None

        if len(matched) == 1:
            return matched[0], None, self._lookup_meta(title, matched[0], matched)

        return None, None, None

    def _lookup_by_source(self, session, source):
        if isinstance(source, str):
            source = [source]
        matched = []
        for source_name in source:
            matched.extend(self.recipes_by_source.get(source_name, []))

        if len(matched) > 1:
            session.last_action = "WAITING_FOR_SELECTION"
            session.pending_results = [self._selection_payload(recipe) for recipe in matched]
            options = [
                f"{idx + 1}. {recipe.get('title') or '제목 미상'}"
                for idx, recipe in enumerate(session.pending_results)
            ]
            message = (
                f"해당 문헌의 레시피가 {len(matched)}개 있습니다. "
                f"번호를 골라주세요. 취소하려면 '취소'를 입력하세요.\n"
                + "\n".join(options)
            )
            return None, message, None

        if len(matched) == 1:
            return matched[0], None, None

        return None, None, None

    def handle_selection(self, session, user_input: str):
        if any(word in user_input for word in ["취소", "그만", "아니", "처음"]):
            self._clear_selection(session)
            return None, "선택을 취소했습니다. 다른 질문이 있으면 다시 입력해주세요."

        matched = session.pending_results
        digit_match = re.search(r"(\d+)", user_input)
        if digit_match:
            idx = int(digit_match.group(1)) - 1
            if 0 <= idx < len(matched):
                selected = self._recipe_from_selection(matched[idx])
                if not selected:
                    return None, "선택한 레시피를 찾을 수 없습니다. 다시 검색해 주세요."
                self._clear_selection(session)
                return selected, None

        return None, "목록에 있는 번호를 정확히 입력해주세요."

    @staticmethod
    def _selection_payload(recipe: dict) -> dict:
        return {
            "recipe_id": recipe.get("recipe_id"),
            "title": recipe.get("title"),
            "source": recipe.get("source") or recipe.get("book_name"),
        }

    def _recipe_from_selection(self, selection: dict) -> dict | None:
        recipe_id = selection.get("recipe_id")
        if recipe_id is not None:
            recipe = self.recipes_by_id.get(str(recipe_id))
            if recipe:
                return recipe

        title = selection.get("title")
        source = selection.get("source")
        candidates = self.recipes_by_title.get(title, [])
        if source:
            for recipe in candidates:
                if (recipe.get("source") or recipe.get("book_name")) == source:
                    return recipe
        return candidates[0] if candidates else None

    def _fuzzy_title_matches(self, title: str) -> list[dict]:
        normalized_query = self._normalize_lookup_text(title)
        if not normalized_query:
            return []

        matched: list[dict] = []
        for candidate_title, recipes in self.recipes_by_title.items():
            normalized_candidate = self._normalize_lookup_text(candidate_title)
            if not normalized_candidate:
                continue
            if normalized_candidate in normalized_query or normalized_query in normalized_candidate:
                matched.extend(recipes)
        return matched

    @staticmethod
    def _lookup_meta(title: str, selected: dict | None, matched: list[dict]) -> dict | None:
        if not selected or not matched:
            return None

        selected_source = selected.get("source") or selected.get("book_name")
        alternate_sources: list[str] = []
        for recipe in matched:
            source = recipe.get("source") or recipe.get("book_name")
            if not source or source == selected_source or source in alternate_sources:
                continue
            alternate_sources.append(source)

        return {
            "title": title,
            "selected_source": selected_source,
            "alternate_sources": alternate_sources,
            "match_count": len(matched),
            "auto_selected": len(matched) > 1,
        }

    @staticmethod
    def _normalize_lookup_text(value: str) -> str:
        normalized = value or ""
        for marker in ("설명해줘", "설명", "상세", "조회", "검색", "찾아줘", "알려줘", "보여줘", "제품", "술", "추천"):
            normalized = normalized.replace(marker, " ")
        normalized = re.sub(r"[^0-9A-Za-z가-힣]+", "", normalized)
        return normalized.lower().strip()

    @staticmethod
    def _clear_selection(session):
        session.last_action = None
        session.pending_results = []

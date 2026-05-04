"""레시피 직접 조회와 중복 문헌 선택 처리."""

import re


class DirectLookupService:
    def __init__(self, raw_data: list[dict]):
        self.raw_data = raw_data

    def lookup(self, session, title: str, source=None):
        matched = [r for r in self.raw_data if r.get("title") == title]

        if source:
            if isinstance(source, str):
                source = [source]
            specific = [
                r for r in matched
                if (r.get("source") or r.get("book_name")) in source
            ]
            if specific:
                return specific[0], None

        if len(matched) > 1:
            session.last_action = "WAITING_FOR_SELECTION"
            session.pending_results = matched
            options = [
                f"{i + 1}. {r.get('source') or r.get('book_name') or '출처 미상'}"
                for i, r in enumerate(matched)
            ]
            message = (
                f"'{title}' 레시피가 {len(matched)}개 있습니다. "
                f"번호를 골라주세요. 취소하려면 '취소'를 입력하세요.\n"
                + "\n".join(options)
            )
            return None, message

        if len(matched) == 1:
            return matched[0], None

        return None, None

    def handle_selection(self, session, user_input: str):
        cancel_words = ["취소", "그만", "아니", "처음"]
        if any(w in user_input for w in cancel_words):
            self._clear_selection(session)
            return None, "선택을 취소했습니다. 다른 질문이 있으면 다시 입력해주세요."

        matched = session.pending_results
        digit_match = re.search(r"(\d+)", user_input)
        if digit_match:
            idx = int(digit_match.group(1)) - 1
            if 0 <= idx < len(matched):
                selected = matched[idx]
                self._clear_selection(session)
                return selected, None

        for recipe in matched:
            source = recipe.get("source") or recipe.get("book_name")
            if source and source in user_input:
                self._clear_selection(session)
                return recipe, None

        return None, "목록에 있는 번호나 문헌 이름을 정확히 입력해주세요."

    @staticmethod
    def _clear_selection(session):
        session.last_action = None
        session.pending_results = []

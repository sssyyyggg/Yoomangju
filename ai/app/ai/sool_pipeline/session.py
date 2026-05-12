"""연계 질문 처리용 세션 상태를 저장함."""


class SoolChatSession:
    """대화 이력, 선택 대기, 현재 술, 직전 결과 목록을 저장함."""

    def __init__(
        self,
        session_id: str | None = None,
        history: list[dict[str, str]] | None = None,
        last_action: str | None = None,
        pending_results: list[dict] | None = None,
        current_recipe_id: str | None = None,
        current_title: str | None = None,
        current_source: str | None = None,
        current_intent: str | None = None,
        current_domain: str | None = None,
        last_query: str | None = None,
        last_results: list[dict] | None = None,
        current_filters: dict | None = None,
        summary: str | None = None,
    ):
        """세션 상태 초기화함."""
        self.session_id = session_id
        self.history = history or []
        self.last_action = last_action
        self.pending_results = pending_results or []
        self.current_recipe_id = current_recipe_id
        self.current_title = current_title
        self.current_source = current_source
        self.current_intent = current_intent
        self.current_domain = current_domain
        self.last_query = last_query
        self.last_results = last_results or []
        self.current_filters = current_filters or self._default_filters()
        self.summary = summary

    def bind_session_id(self, session_id: str):
        """Bind legacy sessions to the Redis key session_id and reject mismatches."""
        if self.session_id and self.session_id != session_id:
            raise ValueError(
                f"Session payload mismatch: expected {session_id}, got {self.session_id}"
            )
        self.session_id = session_id

    def update(self, user_q: str, ai_a: str):
        """최근 대화 이력 저장함. 최대 3턴만 유지함."""
        self.history.append({"q": user_q, "a": ai_a})
        if len(self.history) > 3:
            self.history.pop(0)

    def update_current(
        self,
        recipe_id: str | None,
        title: str | None,
        source: str | None,
        intent: str | None,
        query: str | None,
        domain: str | None = None,
    ):
        """현재 단일 술 연계 기준 갱신함."""
        if recipe_id:
            self.current_recipe_id = recipe_id
        if title:
            self.current_title = title
        if source:
            self.current_source = source
        if intent:
            self.current_intent = intent
        if domain:
            self.current_domain = domain
        if query:
            self.last_query = query

    def update_last_results(
        self,
        results: list[dict],
        intent: str | None,
        query: str | None,
        domain: str | None = None,
    ):
        """직전 추천/검색 결과 목록 저장함."""
        self.last_results = results
        if intent:
            self.current_intent = intent
        if domain:
            self.current_domain = domain
        if query:
            self.last_query = query

    def update_filters(self, filters: dict):
        """결과 목록에 적용한 필터를 누적함."""
        merged = self.current_filters or self._default_filters()
        for key, value in filters.items():
            if isinstance(value, list):
                merged.setdefault(key, [])
                for item in value:
                    if item not in merged[key]:
                        merged[key].append(item)
            elif value is not None:
                merged[key] = value
        self.current_filters = merged

    def clear_current(self):
        """현재 연계 상태 초기화함."""
        self.current_recipe_id = None
        self.current_title = None
        self.current_source = None
        self.current_intent = None
        self.current_domain = None
        self.last_query = None
        self.last_results = []
        self.current_filters = self._default_filters()
        self.summary = None

    def reset_for_domain_change(self, domain: str | None = None):
        """도메인이 바뀌는 새 질문에서는 이전 문맥을 모두 제거함."""
        self.last_action = None
        self.pending_results = []
        self.clear_current()
        if domain:
            self.current_domain = domain

    def to_dict(self) -> dict:
        """Redis 저장용 dict로 변환함."""
        return {
            "session_id": self.session_id,
            "history": self.history,
            "last_action": self.last_action,
            "pending_results": self.pending_results,
            "current_recipe": {
                "id": self.current_recipe_id,
                "title": self.current_title,
                "source": self.current_source,
            },
            "current_recipe_id": self.current_recipe_id,
            "current_title": self.current_title,
            "current_source": self.current_source,
            "current_intent": self.current_intent,
            "current_domain": self.current_domain,
            "last_query": self.last_query,
            "last_results": self.last_results,
            "current_filters": self.current_filters,
            "summary": self.summary,
        }

    @classmethod
    def from_dict(cls, data: dict | None):
        """Redis에서 읽은 dict를 세션 객체로 변환함."""
        if not data:
            return cls()
        current_recipe = data.get("current_recipe") or {}
        return cls(
            session_id=data.get("session_id"),
            history=data.get("history") or [],
            last_action=data.get("last_action"),
            pending_results=data.get("pending_results") or [],
            current_recipe_id=data.get("current_recipe_id") or current_recipe.get("id"),
            current_title=data.get("current_title") or current_recipe.get("title"),
            current_source=data.get("current_source") or current_recipe.get("source"),
            current_intent=data.get("current_intent"),
            current_domain=data.get("current_domain"),
            last_query=data.get("last_query"),
            last_results=data.get("last_results") or [],
            current_filters=data.get("current_filters") or cls._default_filters(),
            summary=data.get("summary"),
        )

    @staticmethod
    def _default_filters() -> dict:
        """결과 목록 후속 필터 기본값 반환함."""
        return {
            "include_ingredients": [],
            "exclude_ingredients": [],
            "taste_keywords": [],
            "min_fermentation_days": None,
            "max_fermentation_days": None,
        }

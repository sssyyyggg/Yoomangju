"""
대화 세션 상태와 세션 갱신 헬퍼.

담당 역할:
- 파이프라인에서 사용하는 세션 상태 보관
- Redis 호환 dict 형태로 직렬화 및 복원
- 현재 술과 직전 결과 문맥을 한 곳에서 갱신

하지 않는 일:
- 질문 해석
- 검색 실행
- 답변 생성
"""

from app.ai.sool_pipeline_v2.models import QueryType, ScopeResolution, ScopeType


class SoolChatSessionV2:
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
        if self.session_id and self.session_id != session_id:
            raise ValueError(
                f"Session payload mismatch: expected {session_id}, got {self.session_id}"
            )
        self.session_id = session_id

    def update(self, user_q: str, ai_a: str):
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
        self.last_results = results
        if intent:
            self.current_intent = intent
        if domain:
            self.current_domain = domain
        if query:
            self.last_query = query

    def update_filters(self, filters: dict):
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
        self.last_action = None
        self.pending_results = []
        self.clear_current()
        if domain:
            self.current_domain = domain

    def to_dict(self) -> dict:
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
        return {
            "include_ingredients": [],
            "exclude_ingredients": [],
            "taste_keywords": [],
            "min_fermentation_days": None,
            "max_fermentation_days": None,
        }


def update_current_from_recipe(
    session: SoolChatSessionV2,
    recipe: dict,
    legacy_intent: str,
    query: str,
    domain: str | None = None,
) -> None:
    session.update_current(
        recipe_id=recipe.get("recipe_id"),
        title=recipe.get("title"),
        source=recipe.get("source") or recipe.get("book_name"),
        intent=legacy_intent,
        query=query,
        domain=domain,
    )


def update_current_from_scope(
    session: SoolChatSessionV2,
    scope: ScopeResolution,
    query_type: str,
    query: str,
    domain: str | None = None,
) -> None:
    if scope.scope_type != ScopeType.EXPLICIT_RECIPE:
        return
    if not scope.target_recipe_id:
        return
    if query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH, QueryType.COMPARE]:
        return
    session.update_current(
        recipe_id=scope.target_recipe_id,
        title=scope.target_title,
        source=scope.target_source,
        intent=query_type,
        query=query,
        domain=domain,
    )


def update_current_from_docs(
    session: SoolChatSessionV2,
    docs: list,
    query_type: str,
    query: str,
    domain: str | None = None,
) -> None:
    if query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH, QueryType.COMPARE]:
        return
    if not docs:
        return
    metadata = getattr(docs[0], "metadata", {})
    session.update_current(
        recipe_id=metadata.get("recipe_id"),
        title=metadata.get("title"),
        source=metadata.get("source"),
        intent=query_type,
        query=query,
        domain=domain,
    )


def update_last_results_from_docs(
    session: SoolChatSessionV2,
    docs: list,
    query_type: str,
    query: str,
    domain: str | None = None,
) -> None:
    if query_type not in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
        return
    if not docs:
        return

    results = []
    seen: set = set()
    for rank, doc in enumerate(docs[:8], 1):
        metadata = getattr(doc, "metadata", {})
        key = (metadata.get("recipe_id"), metadata.get("title"), metadata.get("source"))
        if key in seen:
            continue
        seen.add(key)
        results.append(
            {
                "rank": rank,
                "recipe_id": metadata.get("recipe_id"),
                "title": metadata.get("title"),
                "source": metadata.get("source"),
                "content_preview": getattr(doc, "page_content", "")[:500],
                "metadata": dict(metadata),
                "domain": domain,
            }
        )

    session.update_last_results(results, query_type, query, domain=domain)
    if results:
        titles = ", ".join(item.get("title") or "" for item in results[:3])
        session.summary = f"사용자는 {query} 질문으로 {titles} 등을 추천받았다."

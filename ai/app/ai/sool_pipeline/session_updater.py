"""파이프라인 실행 후 세션 상태 갱신 헬퍼 모음."""

from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import ContextResolution, ContextType, SoolIntent


def update_current_from_recipe(
    session: SoolChatSession,
    recipe: dict,
    intent: str,
    query: str,
    domain: str | None = None,
    is_contextual: bool = False,
) -> None:
    """직접 조회된 레시피로 현재 술 캐시 갱신함."""
    session.update_current(
        recipe_id=recipe.get("recipe_id"),
        title=recipe.get("title"),
        source=recipe.get("source") or recipe.get("book_name"),
        intent=intent,
        query=query if not is_contextual else None,  # 연계 질문이면 최초 쿼리 보존
        domain=domain,
    )


def update_current_from_context(
    session: SoolChatSession,
    context: ContextResolution,
    intent: str,
    query: str,
    domain: str | None = None,
) -> None:
    """질문에 새 술이 명시된 경우 현재 recipe 기준을 먼저 교체함."""
    if context.context_type != ContextType.RECIPE:
        return
    if context.is_contextual:
        return
    if not context.target_recipe_id:
        return
    if intent in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH, SoolIntent.COMPARE]:
        return
    session.update_current(
        recipe_id=context.target_recipe_id,
        title=context.target_title,
        source=context.target_source,
        intent=intent,
        query=query,
        domain=domain,
    )


def update_current_from_docs(
    session: SoolChatSession,
    docs: list,
    intent: str,
    query: str,
    domain: str | None = None,
    is_contextual: bool = False,
) -> None:
    """RAG top 문서로 현재 술 캐시 갱신함. 추천 목록은 갱신 안 함."""
    if not docs:
        return
    metadata = getattr(docs[0], "metadata", {})
    session.update_current(
        recipe_id=metadata.get("recipe_id"),
        title=metadata.get("title"),
        source=metadata.get("source"),
        intent=intent,
        query=query if not is_contextual else None,  # 연계 질문이면 최초 쿼리 보존
        domain=domain,
    )


def update_last_results_from_docs(
    session: SoolChatSession,
    docs: list,
    intent: str,
    query: str,
    domain: str | None = None,
    is_contextual: bool = False,
) -> None:
    """추천/재료검색/비교 결과 목록을 Redis 세션에 저장함."""
    if intent not in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH, SoolIntent.COMPARE]:
        return
    if not docs:
        return

    results = []
    seen: set = set()

    # [보완] 비교 인텐트일 경우, 기존에 보고 있던 술(Current)도 목록에 포함시킴
    if intent == SoolIntent.COMPARE and session.current_recipe_id:
        current_item = {
            "recipe_id": session.current_recipe_id,
            "title": session.current_title,
            "source": session.current_source,
            "domain": domain,
            "is_current": True
        }
        results.append(current_item)
        seen.add((session.current_recipe_id, session.current_title, session.current_source))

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

    # 연계 질문이면 최초 쿼리 보존을 위해 None 전달
    session.update_last_results(results, intent, query if not is_contextual else None, domain=domain)
    if results:
        titles = ", ".join(item.get("title") or "" for item in results[:3])
        session.summary = f"사용자는 {query} 질문으로 {titles} 등을 추천받았다."


def followup_reason(context: ContextResolution, session: SoolChatSession) -> str:
    """연계 질문 이유 문자열 반환함."""
    if context.context_type == ContextType.SELECTION:
        return "WAITING_FOR_SELECTION"
    if context.context_type == ContextType.RESULT_LIST and context.is_contextual:
        return "LAST_RESULTS_SCOPE"
    if context.context_type == ContextType.RECIPE and context.is_contextual and session.current_recipe_id:
        return "CURRENT_RECIPE_CONTEXT"
    if context.context_type == ContextType.RECIPE and not context.is_contextual and context.target_recipe_id:
        return "EXPLICIT_RECIPE_IN_QUESTION"
    return "NONE"


def reference_recipe_ids(context: ContextResolution, docs: list, answer: str = None) -> list[str]:
    """응답에 사용된 레시피 ID 목록 반환함."""
    recipe_ids: list[str] = []

    def add_recipe_id(value, title=None):
        if value is None:
            return
        recipe_id = str(value)
        
        # 만약 답변 텍스트가 제공되면, 답변 내에 타이틀이 명시되어 있는 경우에만 ID를 포함시킵니다.
        if answer and title:
            import re
            clean_title = re.sub(r"\(.*?\)", "", str(title)).strip()
            if clean_title not in answer:
                return
                
        if recipe_id and recipe_id not in recipe_ids:
            recipe_ids.append(recipe_id)

    if context.target_recipe_id:
        # target_title이 없으면 임시로 None 전달하여 검증 우회
        add_recipe_id(context.target_recipe_id, getattr(context, "target_title", None))
        
    for doc in docs or []:
        metadata = getattr(doc, "metadata", {})
        add_recipe_id(metadata.get("recipe_id"), metadata.get("title"))
        
    return recipe_ids

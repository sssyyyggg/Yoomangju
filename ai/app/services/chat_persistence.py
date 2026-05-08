"""MongoDB persistence for AI chat debug data."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from pymongo.errors import PyMongoError

from app.core.database import db_client
from app.core.errors import AIServiceError, ErrorCode


AI_LOGS_COLLECTION = "ai_logs"
CHAT_LISTS_COLLECTION = "chat_lists"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _status_from_result(answer_type: str, llm_generated: bool) -> str:
    if llm_generated:
        return "LLM_GENERATED"
    return {
        "template": "TEMPLATE",
        "fallback_template": "FALLBACK",
        "direct_lookup": "DIRECT_LOOKUP",
    }.get(answer_type, "FALLBACK")


async def persist_chat_turn(
    *,
    session_id: str,
    user_id: int | None,
    question: str,
    answer: str,
    answer_type: str,
    llm_generated: bool,
    intent: str,
    is_followup: bool,
    reference_recipe_ids: list[str],
    retrieval: dict | None,
    timings: dict[str, float],
):
    """Persist one AI debug log and one question/answer summary."""
    if db_client.db is None:
        raise AIServiceError(ErrorCode.MONGO_UNAVAILABLE)

    timestamp = _utc_now_iso()
    related_recipe_ids = reference_recipe_ids or []
    ai_metadata = {
        "intent": intent,
        "is_followup": is_followup,
        "llm_generated": llm_generated,
        "answer_type": answer_type,
        "reference_recipe_ids": related_recipe_ids,
        "timings": timings,
    }

    try:
        await db_client.db[AI_LOGS_COLLECTION].insert_one(
            {
                "log_id": str(uuid4()),
                "session_id": session_id,
                "user_id": user_id,
                "question": question,
                "answer": answer,
                "retrieval": retrieval,
                "ai_metadata": ai_metadata,
                "created_at": timestamp,
            }
        )

        await db_client.db[CHAT_LISTS_COLLECTION].insert_one(
            {
                "session_id": session_id,
                "user_id": user_id,
                "recipe_id": related_recipe_ids[0] if related_recipe_ids else None,
                "question": question,
                "answer": answer,
                "status": _status_from_result(answer_type, llm_generated),
                "created_at": timestamp,
            }
        )
    except (PyMongoError, OSError) as exc:
        raise AIServiceError(ErrorCode.MONGO_UNAVAILABLE) from exc

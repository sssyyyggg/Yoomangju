"""MongoDB 채팅 적재 서비스."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.core.database import db_client


CHAT_HISTORY_COLLECTION = "chat_history"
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
    """질문/답변 한 턴을 chat_history와 chat_lists에 저장함."""
    if db_client.db is None:
        raise RuntimeError("MongoDB is not connected.")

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

    await db_client.db[CHAT_HISTORY_COLLECTION].update_one(
        {"sessionId": session_id},
        {
            "$setOnInsert": {"sessionId": session_id},
            "$push": {
                "messages": {
                    "$each": [
                        {
                            "messageId": str(uuid4()),
                            "role": "user",
                            "content": question,
                            "timestamp": timestamp,
                            "relatedRecipeIds": related_recipe_ids,
                            "retrieval": None,
                            "aiMetadata": None,
                        },
                        {
                            "messageId": str(uuid4()),
                            "role": "assistant",
                            "content": answer,
                            "timestamp": timestamp,
                            "relatedRecipeIds": related_recipe_ids,
                            "retrieval": retrieval,
                            "aiMetadata": ai_metadata,
                        },
                    ]
                }
            },
        },
        upsert=True,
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

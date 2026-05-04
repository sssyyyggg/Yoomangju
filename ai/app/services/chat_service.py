"""Chat API service."""

import json

from app.ai.sool_pipeline.engine import get_engine_async
from app.ai.sool_pipeline.session import SoolChatSession
from app.core.redis import redis_cache
from app.schemas.chat import ChatRequest, ChatResponse


SESSION_TTL_SECONDS = 60 * 60 * 24


def _session_key(session_id: str) -> str:
    return f"ai:chat:session:{session_id}"


async def _load_session(session_id: str) -> SoolChatSession:
    """Load chat session from Redis."""
    if not redis_cache.client:
        raise RuntimeError("Redis is not connected.")
    raw = await redis_cache.client.get(_session_key(session_id))
    if raw:
        try:
            return SoolChatSession.from_dict(json.loads(raw))
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Invalid Redis session payload: {session_id}") from exc
    return SoolChatSession()


async def _save_session(session_id: str, session: SoolChatSession):
    """Save chat session to Redis."""
    if not redis_cache.client:
        raise RuntimeError("Redis is not connected.")
    await redis_cache.client.set(
        _session_key(session_id),
        json.dumps(session.to_dict(), ensure_ascii=False),
        ex=SESSION_TTL_SECONDS,
    )


async def get_chat_response(request: ChatRequest) -> ChatResponse:
    engine = await get_engine_async()
    session = await _load_session(request.session_id)
    result = engine.handle_request(session, request.question, run_llm=True)
    await _save_session(request.session_id, session)
    return ChatResponse(
        question=request.question,
        answer=result.answer,
        llm_generated=result.llm_generated,
        is_followup=(result.retrieval or {}).get("is_followup", False),
        context_type=(result.retrieval or {}).get("context_type"),
        reference_titles=(result.retrieval or {}).get("reference_titles", []),
        reference_sources=(result.retrieval or {}).get("reference_sources", []),
    )

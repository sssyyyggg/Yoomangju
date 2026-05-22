"""Chat API service."""

import json
import logging

from redis.exceptions import RedisError

from app.ai.sool_pipeline.engine import get_engine_async
from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import SoolDomain
from app.core.errors import AIServiceError, ErrorCode
from app.core.redis import redis_cache
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_persistence import persist_chat_turn
from app.services.session_lock import session_lock


SESSION_TTL_SECONDS = 60 * 60 * 24
log = logging.getLogger("uvicorn.error")


def _session_key(session_id: str) -> str:
    return f"ai:chat:session:{session_id}"


def _normalize_liquor_type(liquor_type: str) -> str:
    if liquor_type == SoolDomain.MODERN:
        return SoolDomain.MODERN
    return SoolDomain.TRADITIONAL


async def _load_session(session_id: str) -> SoolChatSession:
    """Load chat session from Redis."""
    if not redis_cache.client:
        raise AIServiceError(ErrorCode.REDIS_UNAVAILABLE)
    try:
        raw = await redis_cache.client.get(_session_key(session_id))
    except (RedisError, OSError) as exc:
        raise AIServiceError(ErrorCode.REDIS_UNAVAILABLE) from exc
    if raw:
        try:
            session = SoolChatSession.from_dict(json.loads(raw))
            session.bind_session_id(session_id)
            log.info("Redis session payload verified: session_id=%s", session_id)
            return session
        except json.JSONDecodeError as exc:
            raise AIServiceError(ErrorCode.INVALID_SESSION_PAYLOAD) from exc
        except ValueError as exc:
            raise AIServiceError(ErrorCode.INVALID_SESSION_PAYLOAD) from exc
    return SoolChatSession(session_id=session_id)


async def _save_session(session_id: str, session: SoolChatSession):
    """Save chat session to Redis."""
    if not redis_cache.client:
        raise AIServiceError(ErrorCode.REDIS_UNAVAILABLE)
    try:
        session.bind_session_id(session_id)
    except ValueError as exc:
        raise AIServiceError(ErrorCode.INVALID_SESSION_PAYLOAD) from exc
    try:
        await redis_cache.client.set(
            _session_key(session_id),
            json.dumps(session.to_dict(), ensure_ascii=False),
            ex=SESSION_TTL_SECONDS,
        )
    except (RedisError, OSError) as exc:
        raise AIServiceError(ErrorCode.REDIS_UNAVAILABLE) from exc


async def get_chat_response(request: ChatRequest) -> ChatResponse:
    engine = await get_engine_async()
    domain = _normalize_liquor_type(request.liquorType)
    async with session_lock(request.session_id):
        session = await _load_session(request.session_id)
        result = engine.handle_request(session, request.question, domain=domain, run_llm=True)
        await _save_session(request.session_id, session)
        await persist_chat_turn(
            session_id=request.session_id,
            user_id=request.user_id,
            question=request.question,
            answer=result.answer,
            answer_type=result.answer_type,
            llm_generated=result.llm_generated,
            intent=result.route.intent,
            is_followup=(result.retrieval or {}).get("is_followup", False),
            reference_recipe_ids=(result.retrieval or {}).get("reference_recipe_ids", []),
            retrieval=result.retrieval,
            timings=result.timings,
        )

    return ChatResponse(
        question=request.question,
        answer=result.answer,
        llm_generated=result.llm_generated,
        is_followup=(result.retrieval or {}).get("is_followup", False),
        context_type=(result.retrieval or {}).get("context_type"),
        reference_recipe_ids=(result.retrieval or {}).get("reference_recipe_ids", []),
        summary=(result.retrieval or {}).get("summary"),
    )

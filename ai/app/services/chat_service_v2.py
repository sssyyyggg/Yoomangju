"""v2 Chat API service."""

import json
import logging
from typing import Literal

from redis.exceptions import RedisError

from app.ai.sool_pipeline_v2.engine import get_engine_v2_async
from app.ai.sool_pipeline_v2.models import SoolDomain
from app.ai.sool_pipeline_v2.session import SoolChatSessionV2
from app.core.errors import AIServiceError, ErrorCode
from app.core.redis import redis_cache
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_persistence import persist_chat_turn
from app.services.session_lock import session_lock


SESSION_TTL_SECONDS = 60 * 60 * 24
log = logging.getLogger("uvicorn.error")


def _session_key(session_id: str) -> str:
    return f"ai:chat:v2:session:{session_id}"


def _normalize_liquor_type(liquor_type: Literal["traditional", "modern"]) -> str:
    if liquor_type == "traditional":
        return SoolDomain.TRADITIONAL
    return SoolDomain.MODERN


async def _load_session(session_id: str) -> SoolChatSessionV2:
    if not redis_cache.client:
        raise AIServiceError(ErrorCode.REDIS_UNAVAILABLE)
    try:
        raw = await redis_cache.client.get(_session_key(session_id))
    except (RedisError, OSError) as exc:
        raise AIServiceError(ErrorCode.REDIS_UNAVAILABLE) from exc
    if raw:
        try:
            session = SoolChatSessionV2.from_dict(json.loads(raw))
            session.bind_session_id(session_id)
            log.info("Redis v2 session payload verified: session_id=%s", session_id)
            return session
        except json.JSONDecodeError as exc:
            raise AIServiceError(ErrorCode.INVALID_SESSION_PAYLOAD) from exc
        except ValueError as exc:
            raise AIServiceError(ErrorCode.INVALID_SESSION_PAYLOAD) from exc
    return SoolChatSessionV2(session_id=session_id)


async def _save_session(session_id: str, session: SoolChatSessionV2):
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


async def _delete_session(session_id: str):
    if not redis_cache.client:
        raise AIServiceError(ErrorCode.REDIS_UNAVAILABLE)
    try:
        await redis_cache.client.delete(_session_key(session_id))
    except (RedisError, OSError) as exc:
        raise AIServiceError(ErrorCode.REDIS_UNAVAILABLE) from exc


async def get_chat_response_v2(request: ChatRequest) -> ChatResponse:
    log.info('[service] request_start session_id=%s user_id=%s question="%s"', request.session_id, request.user_id, request.question)
    engine = await get_engine_v2_async()
    domain = _normalize_liquor_type(request.liquorType)
    async with session_lock(f"v2:{request.session_id}"):
        await _delete_session(request.session_id)
        session = await _load_session(request.session_id)
        log.info(
            "[service] session_loaded session_id=%s current_domain=%s current_recipe_id=%s last_action=%s last_results_count=%s",
            request.session_id,
            session.current_domain,
            session.current_recipe_id,
            session.last_action,
            len(session.last_results),
        )
        result = engine.handle_request(session, request.question, domain=domain, run_llm=True)
        await _save_session(request.session_id, session)
        await persist_chat_turn(
            session_id=f"v2:{request.session_id}",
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
    log.info(
        "[service] request_done session_id=%s answer_type=%s llm_called=%s is_followup=%s total_ms=%s",
        request.session_id,
        result.answer_type,
        result.llm_generated,
        (result.retrieval or {}).get("is_followup", False),
        result.timings.get("total_ms"),
    )

    return ChatResponse(
        question=request.question,
        answer=result.answer,
        llm_generated=result.llm_generated,
        is_followup=(result.retrieval or {}).get("is_followup", False),
        context_type=(result.retrieval or {}).get("context_type"),
        reference_recipe_ids=(result.retrieval or {}).get("reference_recipe_ids", []),
    )

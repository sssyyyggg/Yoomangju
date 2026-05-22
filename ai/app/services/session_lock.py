"""Redis-backed session lock helpers."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from uuid import uuid4

from redis.exceptions import RedisError

from app.core.errors import AIServiceError, ErrorCode
from app.core.redis import redis_cache


LOCK_TTL_SECONDS = 30
log = logging.getLogger("uvicorn.error")


class SessionLockError(RuntimeError):
    """Raised when a session lock cannot be acquired."""


def _lock_key(session_id: str) -> str:
    return f"ai:chat:session-lock:{session_id}"


@asynccontextmanager
async def session_lock(session_id: str, ttl_seconds: int = LOCK_TTL_SECONDS):
    if not redis_cache.client:
        raise AIServiceError(ErrorCode.REDIS_UNAVAILABLE)

    key = _lock_key(session_id)
    token = str(uuid4())
    try:
        acquired = await redis_cache.client.set(key, token, ex=ttl_seconds, nx=True)
    except (RedisError, OSError) as exc:
        raise AIServiceError(ErrorCode.REDIS_UNAVAILABLE) from exc
    if not acquired:
        log.info("Session lock already held: session_id=%s", session_id)
        raise SessionLockError(f"Session is already processing: {session_id}")

    log.info("Session lock acquired: session_id=%s ttl_seconds=%s", session_id, ttl_seconds)
    try:
        yield
    finally:
        try:
            released = await redis_cache.client.eval(
                """
                if redis.call("get", KEYS[1]) == ARGV[1] then
                    return redis.call("del", KEYS[1])
                end
                return 0
                """,
                1,
                key,
                token,
            )
            log.info("Session lock released: session_id=%s released=%s", session_id, bool(released))
        except (RedisError, OSError):
            log.exception("Failed to release session lock: session_id=%s", session_id)

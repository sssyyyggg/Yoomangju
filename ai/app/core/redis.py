"""Redis connection management."""

import redis.asyncio as redis
from redis.exceptions import RedisError

from app.core.config import settings


class RedisCache:
    client: redis.Redis | None = None


redis_cache = RedisCache()


async def connect_to_redis():
    """Connect to Redis. Startup fails if Redis is unavailable."""
    print("Connecting to Redis...")
    client = redis.Redis(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        password=settings.REDIS_PASSWORD,
        decode_responses=True,
    )

    try:
        await client.ping()
        redis_cache.client = client
        print("Connected to Redis.")
    except (RedisError, OSError) as exc:
        redis_cache.client = None
        await client.aclose()
        print(f"Redis connection failed: {exc}")
        raise


async def close_redis_connection():
    """Close Redis connection."""
    if redis_cache.client:
        print("Closing Redis connection...")
        await redis_cache.client.aclose()
        redis_cache.client = None
        print("Redis connection closed.")

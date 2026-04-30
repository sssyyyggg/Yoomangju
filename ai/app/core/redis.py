import redis.asyncio as redis
from app.core.config import settings

class RedisCache:
    client: redis.Redis = None

redis_cache = RedisCache()

async def connect_to_redis():
    print("Connecting to Redis...")
    redis_cache.client = redis.Redis(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        password=settings.REDIS_PASSWORD,
        decode_responses=True
    )
    print("Connected to Redis.")

async def close_redis_connection():
    if redis_cache.client:
        print("Closing Redis connection...")
        await redis_cache.client.aclose()
        print("Redis connection closed.")

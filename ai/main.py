from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.core.database import connect_to_mongo, close_mongo_connection
from app.core.database import db_client
from app.core.mongo_bootstrap import bootstrap_mongo_data
from app.core.redis import connect_to_redis, close_redis_connection
from app.core.redis import redis_cache
from app.api.v1.router import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        print("Starting up...")
        await connect_to_redis()
        await connect_to_mongo()
        # MongoDB 데이터 적재
        await bootstrap_mongo_data()
        print("Startup complete.")
        yield
    except Exception as e:
        print(f"Startup failed: {e}")
        raise e
    finally:
        print("Shutting down...")
        await close_mongo_connection()
        await close_redis_connection()
app = FastAPI(
    title="원인터내셔널 AI 검색/챗봇 서버",
    description="순수 100% REST API 환경 (검색, 생성, 데이터 적재 통일)",
    version="1.0.0",
    lifespan=lifespan,
    root_path="/ai"
)

# API v1 라우터 등록
app.include_router(api_router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/health/ready", tags=["Health Check"])
async def health_check():
    try:
        checks = {}
        if redis_cache.client:
            await redis_cache.client.ping()
            checks["redis"] = "ok"
        else:
            checks["redis"] = "disabled"

        if db_client.client:
            await db_client.client.admin.command("ping")
            checks["mongo"] = "ok"
        else:
            checks["mongo"] = "disabled"

        status = "ok" if all(value == "ok" for value in checks.values()) else "degraded"
        return {"status": status, "checks": checks}
    except Exception as e:
        return {"status": "error", "detail": str(e)}

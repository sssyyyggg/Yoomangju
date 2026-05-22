from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.database import close_mongo_connection, connect_to_mongo, db_client
from app.core.exception_handlers import register_exception_handlers
from app.core.mongo_bootstrap import bootstrap_mongo_data
from app.core.redis import close_redis_connection, connect_to_redis, redis_cache


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        print("Starting up...")
        await connect_to_redis()
        await connect_to_mongo()
        await bootstrap_mongo_data()
        
        # v2 RAG 모델 사전 로드
        from app.ai.sool_pipeline_v2.engine import get_engine_v2_async
        print("Pre-loading SoolMasterEngineV2 RAG models...")
        await get_engine_v2_async(load_rag=True)
        print("SoolMasterEngineV2 RAG models loaded.")
        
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
    title="유망주 AI 서버 API",
    description="Chatbot 응답 생성, DB 조회, Chatbot 디버깅용 API",
    version="1.0.0",
    lifespan=lifespan,
    root_path="/ai",
)

register_exception_handlers(app)
app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["상태 확인"], summary="상태 확인")
def health():
    return {"status": "ok"}


@app.get("/health/ready", tags=["상태 확인"], summary="상태 확인 - 의존성 연결 확인")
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

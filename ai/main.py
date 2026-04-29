from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.core.database import db_client, connect_to_mongo, close_mongo_connection
from app.core.redis import redis_cache, connect_to_redis, close_redis_connection
from app.api.v1.router import api_router

from dotenv import load_dotenv
load_dotenv(".env")

from app.api import router_endpoints # 백엔드에서 수정
from app.api.router_endpoints import router as ai_router # 백엔드에서 수정
app = FastAPI(root_path="/ai") # 백엔드에서 수정

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        print("Starting up...")
        await connect_to_redis()
        await connect_to_mongo()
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
    lifespan=lifespan
)

# API v1 라우터 등록
app.include_router(api_router, prefix="/api/v1")

@app.get("/health", tags=["Health Check"])
async def health_check():
    try:
        await redis_cache.client.ping()
        await db_client.client.admin.command("ping")
        return {"status": "ok"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}

app.include_router(router_endpoints.router, prefix="/api/ai") # 백엔드에서 수정
app.include_router(ai_router, prefix="/api/ai", tags=["Semantic Router"]) # 백엔드에서 수정
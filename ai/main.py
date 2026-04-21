from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.core.database import connect_to_mongo, close_mongo_connection
from app.core.redis import connect_to_redis, close_redis_connection
from app.api.v1.router import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    await connect_to_redis()
    yield
    # Shutdown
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
    return {"status": "ok", "message": "유망주 AI API 서버 정상 작동 중입니다."}

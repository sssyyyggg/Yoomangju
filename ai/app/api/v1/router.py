from fastapi import APIRouter
from app.api.v1 import ai_debug, chat, db_lookup
api_router = APIRouter()

# 하위 모듈 라우터 묶기
api_router.include_router(chat.router, prefix="/chat", tags=["AI Chat (RAG)"])
api_router.include_router(ai_debug.router, prefix="/ai-debug", tags=["AI Pipeline Debug"])
api_router.include_router(db_lookup.router, prefix="/db", tags=["DB 조회"])
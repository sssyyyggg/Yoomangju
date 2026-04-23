from fastapi import APIRouter
from app.api.v1 import chat, search, embed, test_llm
api_router = APIRouter()

# 하위 모듈 라우터 묶기
api_router.include_router(test_llm.router, prefix="/test_chat", tags=["Test AI Chat"])
api_router.include_router(chat.router, prefix="/chat", tags=["AI Chat (RAG)"])
api_router.include_router(search.router, prefix="/search", tags=["Similarity Search"])
api_router.include_router(embed.router, prefix="/embed", tags=["Data Embedder (Admin)"])

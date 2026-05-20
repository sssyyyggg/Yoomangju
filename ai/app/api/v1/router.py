from fastapi import APIRouter

from app.api.v1 import ai_debug, ai_debug_v2, chat, chat_v2, db_lookup, ops


api_router = APIRouter()

api_router.include_router(chat.router, prefix="/chat", tags=["Chatbot v2"])
api_router.include_router(chat_v2.router, prefix="/chat/v1", tags=["Chatbot v1 legacy"])
api_router.include_router(ai_debug.router, prefix="/ai-debug", tags=["Chatbot debug"])
api_router.include_router(ai_debug_v2.router, prefix="/ai-debug/v2", tags=["Chatbot debug v2"])
api_router.include_router(db_lookup.router, prefix="/db", tags=["DB lookup"])
api_router.include_router(ops.router, prefix="/ops", tags=["Ops"])

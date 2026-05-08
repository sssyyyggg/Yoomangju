from fastapi import APIRouter, HTTPException

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import get_chat_response
from app.services.session_lock import SessionLockError


router = APIRouter()


@router.post(
    "",
    response_model=ChatResponse,
    summary="Chatbot 응답 생성",
    description="질문과 세션 ID를 받아 RAG 기반 Chatbot 답변을 생성합니다.",
)
async def generate_chat_response(request: ChatRequest):
    try:
        return await get_chat_response(request)
    except SessionLockError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

from fastapi import APIRouter

from app.schemas.api import ApiResponse, success_response
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service_v2 import get_chat_response_v2


router = APIRouter()


@router.post(
    "",
    response_model=ApiResponse[ChatResponse],
    summary="Chatbot v2 응답 생성",
    description="질문과 세션 ID를 받아 v2 파이프라인 기반 Chatbot 답변을 생성합니다.",
)
async def generate_chat_response_v2(request: ChatRequest):
    return success_response(await get_chat_response_v2(request))


from fastapi import APIRouter

from app.schemas.api import ApiResponse, success_response
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service_v2 import get_chat_response_v2


router = APIRouter()


@router.post(
    "",
    response_model=ApiResponse[ChatResponse],
    summary="Chatbot v2 answer",
    description="Generate a chatbot answer using the v2 pipeline.",
)
async def generate_chat_response(request: ChatRequest):
    return success_response(await get_chat_response_v2(request))

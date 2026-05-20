from fastapi import APIRouter

from app.schemas.api import ApiResponse, success_response
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import get_chat_response


router = APIRouter()


@router.post(
    "",
    response_model=ApiResponse[ChatResponse],
    summary="Chatbot v1 answer",
    description="Generate a chatbot answer using the v1 pipeline.",
)
async def generate_chat_response_v1(request: ChatRequest):
    return success_response(await get_chat_response(request))

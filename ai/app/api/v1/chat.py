# FastAPI 라우터 엔드포인트(POST /api/v1/chat)를 정의하여 Spring 서버와의 통신 접점을 만드는 파일입니다.
from fastapi import APIRouter
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import get_chat_response

router = APIRouter()

@router.post("", response_model=ChatResponse)
async def generate_chat_response(request: ChatRequest):
    """
    들어온 질문에 대해 RAG 파이프라인을 가동하여 응답을 반환합니다.
    """
    # 1. RAG 파이프라인 서비스 호출
    response = await get_chat_response(request)
    
    return response

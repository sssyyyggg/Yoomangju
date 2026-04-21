from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

class ChatRequest(BaseModel):
    user_id: str
    message: str

@router.post("")
async def generate_chat_response(request: ChatRequest):
    """
    들어온 질문에 대해 RAG 파이프라인을 가동하여 응답을 반환합니다.
    (추후 StreamingResponse 즉, SSE 스트리밍 통신으로 교체 예정입니다.)
    """
    # TODO: 1. Redis에서 과거 대화 이력 꺼내오기
    # TODO: 2. FAISS 기반 관련 문서 검색하기
    # TODO: 3. LLM API (Gemini 등) 호출하여 응답 생성하기
    return {
        "status": "success", 
        "reply": f"'{request.message}' 에 대한 가상 AI 응답입니다."
    }

# RAG 파이프라인을 호출하고 비즈니스 로직을 처리하는 서비스 계층 파일입니다.
from app.schemas.chat import ChatRequest, ChatResponse
from app.ai.rag import process_chat_query

async def get_chat_response(request: ChatRequest) -> ChatResponse:
    """
    사용자의 요청(ChatRequest)을 받아 RAG 파이프라인(process_chat_query)을 실행하고
    그 결과(ChatResponse)를 반환합니다.
    """
    # 필요한 경우 여기에서 session_id를 기반으로 Redis 이력을 추가 조회할 수 있습니다.
    response = await process_chat_query(request)
    return response

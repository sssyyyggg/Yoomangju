# 질문 -> 임베딩 -> 검색 -> LLM 답변(또는 반려)으로 이어지는 RAG 파이프라인의 전체 흐름을 제어하는 파일
from app.ai.embedder import get_embedding
from app.ai.vector_store import search_relevant_docs
from app.ai.llm import generate_answer
from app.schemas.chat import ChatRequest, ChatResponse

async def process_chat_query(request: ChatRequest) -> ChatResponse:
    """
    질문을 임베딩하고 유사한 문서를 검색한 뒤, 
    threshold(0.75)를 넘는 문서가 있으면 LLM 답변을 생성하고,
    없으면 llm_generated=False로 반환합니다.
    """
    question = request.question
    session_id = request.session_id
    
    # # 1. 질문 임베딩
    # try:
    #     embedding = await get_embedding(question)
    # except Exception as e:
    #     print(f"Embedding error: {e}")
    #     return ChatResponse(
    #         session_id=session_id, recipe_id="", question=question,
    #         llm_generated=False, answer="임베딩 처리 중 오류가 발생했습니다."
    #     )

    # # 2. 유사 문서 검색 (threshold 0.75)
    # relevant_docs = search_relevant_docs(embedding, top_k=3, threshold=0.75)
    
    # if not relevant_docs:
    #     # 관련 문서가 없는 경우
    #     return ChatResponse(
    #         session_id=session_id, recipe_id="", question=question,
    #         llm_generated=False, answer="관련도가 낮은 질문이거나 해당하는 정보를 찾을 수 없습니다."
    #     )
        
    #  3. 컨텍스트 구성
    # context_text = "\n\n".join([str(item['doc']) for item in relevant_docs])
    # recipes_info = [item['doc'] for item in relevant_docs]
    
    #  가장 연관도 높은 첫 번째 문서의 recipe_id 추출 (구조에 따라 수정 필요)
    # top_recipe_id = ""
    # if isinstance(relevant_docs[0]['doc'], dict):
    #     top_recipe_id = relevant_docs[0]['doc'].get("recipe_id", "")
    # elif hasattr(relevant_docs[0]['doc'], "recipe_id"):
    #     top_recipe_id = relevant_docs[0]['doc'].recipe_id
    
    # 4. LLM 답변 생성
    try:
        answer = await generate_answer(question, context_text)
        return ChatResponse(
            # session_id=session_id,
            # recipe_id=top_recipe_id,
            question=question,
            llm_generated=True,
            answer=answer,
            # context_recipes=recipes_info
        )
    except Exception as e:
        print(f"LLM generation error: {e}")
        return ChatResponse(
            session_id=session_id, recipe_id="", question=question,
            llm_generated=False, answer="답변 생성 중 오류가 발생했습니다."
        )

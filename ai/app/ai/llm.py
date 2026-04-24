# 검색된 컨텍스트를 프롬프트에 주입해 최종 답변 생성
import openai
from app.core.config import settings

# TODO(추후 수정 필요): 실제 운영 시 토큰 관리 및 API KEY 보안 방식 변경 고려
client = openai.AsyncOpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL
)

async def generate_answer(question: str, context: str) -> str:
    """컨텍스트를 기반으로 사용자의 질문에 대한 답변을 생성합니다."""
    
    prompt = f"""당신은 전통주 레시피 추천 및 관련 질문에 답변하는 챗봇입니다.
다음 제공된 정보를 바탕으로 사용자의 질문에 답변해 주세요.
정보에 없는 내용은 추측하지 말고 솔직하게 모른다고 답변하세요.

[정보]
{context}

[사용자 질문]
{question}
"""

    response = await client.chat.completions.create(
        model=settings.OPENAI_CHAT_MODEL,
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.0
    )
    
    return response.choices[0].message.content

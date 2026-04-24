from fastapi import APIRouter
from openai import AsyncOpenAI
from app.core.config import settings



router = APIRouter()
client = AsyncOpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL
)

# 기존 RAG API들 아래에 추가
@router.get("/test-llm")
async def test_llm():
    try:
        response = await client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[
                {"role": "user", "content": "막걸리 설명해줘"}
            ]
        )

        return {
            "status": "success",
            "result": response.choices[0].message.content
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
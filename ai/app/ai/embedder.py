# 질문 텍스트를 text-embedding-3-small로 임베딩
from app.core.config import settings
from openai import AsyncOpenAI

# TODO(추후 수정 필요): 외부에서 API KEY를 주입받는 방식으로 변경해야 할 수 있습니다.
client = AsyncOpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL
)

async def get_embedding(text: str) -> list[float]:
    """입력된 텍스트의 임베딩 벡터를 반환합니다."""
    response = await client.embeddings.create(
        input=text,
        model=settings.OPENAI_EMBEDDING_MODEL
    )
    return response.data[0].embedding
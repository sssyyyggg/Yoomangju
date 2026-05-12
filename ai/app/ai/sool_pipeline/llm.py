"""LLM 답변 생성, 토큰 사용량 수집, 연계질문 재작성."""

from openai import OpenAI, OpenAIError

from app.ai.sool_pipeline.types import LLMResult, SoolDomain, TokenUsage
from app.core.config import settings
from app.core.errors import AIServiceError, ErrorCode


client = OpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL,
)


def generate_answer(
    question: str,
    context: str,
    intent: str = "UNKNOWN",
    domain: str = SoolDomain.TRADITIONAL,
) -> LLMResult:
    """검색 context 기반 최종 답변 생성함."""
    intent_guide = {
        "RECIPE_DETAIL": "제조법, 재료, 과정 중심으로 답변함.",
        "RECOMMEND": "추천 이유와 근거를 함께 답변함.",
        "COMPARE": "차이점과 공통점을 구분해서 답변함.",
        "INGREDIENT_SEARCH": "재료 조건과 관련된 술을 중심으로 답변함.",
        "UNKNOWN": "질문과 가장 관련 있는 정보만 사용해 답변함.",
    }.get(intent, "질문과 가장 관련 있는 정보만 사용해 답변함.")

    if domain == SoolDomain.MODERN:
        domain_expert = "현대주 제품 정보와 추천 질문에 답변하는 전문가"
        system_prompt = "You are a helpful assistant specialized in modern Korean liquor products."
    else:
        domain_expert = "전통주 레시피와 추천 질문에 답변하는 전문가"
        system_prompt = "You are a helpful assistant specialized in traditional Korean liquor."

    prompt = f"""
당신은 {domain_expert}입니다.

규칙:
- 반드시 제공된 정보만 사용함
- 정보에 없는 내용은 추측하지 말고 정보가 없다고 답변함
- 같은 이름의 술이라도 출처가 다르면 구분해서 설명함
- 가능하면 술 이름과 출처를 함께 표시함
- 현재 질문 의도: {intent}
- 답변 방향: {intent_guide}

[정보]
{context}

[사용자 질문]
{question}
""".strip()

    try:
        response = client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant specialized in traditional Korean liquor.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=settings.OPENAI_TEMPERATURE,
        )
    except OpenAIError as exc:
        raise AIServiceError(ErrorCode.UPSTREAM_LLM_ERROR) from exc

    return LLMResult(
        answer=response.choices[0].message.content or "",
        token_usage=_token_usage(response),
    )



def _token_usage(response) -> TokenUsage | None:
    """OpenAI 응답에서 토큰 사용량 추출함."""
    if not response.usage:
        return None
    return TokenUsage(
        prompt_tokens=response.usage.prompt_tokens,
        completion_tokens=response.usage.completion_tokens,
        total_tokens=response.usage.total_tokens,
    )

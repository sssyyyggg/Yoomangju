"""LLM 답변 생성, 토큰 사용량 수집, 연계질문 재작성."""

from openai import OpenAI

from app.ai.sool_pipeline.types import LLMResult, TokenUsage
from app.core.config import settings


client = OpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL,
)


def generate_answer(question: str, context: str, intent: str = "UNKNOWN") -> LLMResult:
    """검색 context 기반 최종 답변 생성함."""
    intent_guide = {
        "RECIPE_DETAIL": "제조법, 재료, 과정 중심으로 답변함.",
        "RECOMMEND": "추천 이유와 근거를 함께 답변함.",
        "COMPARE": "차이점과 공통점을 구분해서 답변함.",
        "INGREDIENT_SEARCH": "재료 조건과 관련된 술을 중심으로 답변함.",
        "UNKNOWN": "질문과 가장 관련 있는 정보만 사용해 답변함.",
    }.get(intent, "질문과 가장 관련 있는 정보만 사용해 답변함.")

    prompt = f"""
당신은 전통주 레시피와 추천 질문에 답변하는 전문가입니다.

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

    return LLMResult(
        answer=response.choices[0].message.content or "",
        token_usage=_token_usage(response),
    )


def rewrite_followup_question(
    question: str,
    history: list[dict[str, str]],
    current_title: str | None = None,
    current_source: str | None = None,
    current_recipe_id: str | None = None,
) -> str:
    """이전 대화 기반으로 연계질문을 독립 질문으로 재작성함."""
    history_text = _history_to_text(history)
    current_context = _current_context_to_text(current_title, current_source, current_recipe_id)
    if not history_text and not current_context:
        return question

    prompt = f"""
아래 대화 이력을 보고 현재 질문을 검색에 적합한 독립 질문으로 바꿔라.

규칙:
- 전통주 이름, 출처, 재료, 과정 조건을 이전 대화에서 가져와 보완함
- 현재 술 정보가 있으면 현재 술 정보를 가장 우선 사용함
- 현재 질문이 이미 독립 질문이면 그대로 반환함
- 설명 없이 재작성된 질문 한 문장만 반환함
- 모르는 정보는 새로 만들지 않음

[현재 술 정보]
{current_context}

[이전 대화]
{history_text}

[현재 질문]
{question}
""".strip()

    response = client.chat.completions.create(
        model=settings.OPENAI_CHAT_MODEL,
        messages=[
            {
                "role": "system",
                "content": "Rewrite follow-up questions into standalone Korean search queries.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    rewritten = (response.choices[0].message.content or "").strip()
    return rewritten or question


def _current_context_to_text(
    current_title: str | None,
    current_source: str | None,
    current_recipe_id: str | None,
) -> str:
    """현재 술 캐시를 프롬프트 텍스트로 변환함."""
    parts = []
    if current_title:
        parts.append(f"술 이름: {current_title}")
    if current_source:
        parts.append(f"출처: {current_source}")
    if current_recipe_id:
        parts.append(f"recipe_id: {current_recipe_id}")
    return "\n".join(parts)


def _history_to_text(history: list[dict[str, str]]) -> str:
    """최근 대화 이력을 프롬프트 텍스트로 변환함."""
    lines = []
    for item in history[-3:]:
        user_q = item.get("q", "")
        ai_a = item.get("a", "")
        if user_q:
            lines.append(f"사용자: {user_q}")
        if ai_a:
            lines.append(f"AI: {ai_a[:700]}")
    return "\n".join(lines)


def _token_usage(response) -> TokenUsage | None:
    """OpenAI 응답에서 토큰 사용량 추출함."""
    if not response.usage:
        return None
    return TokenUsage(
        prompt_tokens=response.usage.prompt_tokens,
        completion_tokens=response.usage.completion_tokens,
        total_tokens=response.usage.total_tokens,
    )

"""2026-04-29 CLI 프로토타입 LLM 호출부."""

from openai import OpenAI
from config import settings

client = OpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL
)

def generate_answer(question: str, context: str, intent: str = "UNKNOWN") -> str:
    """컨텍스트 기반 답변 생성"""

    intent_guide = {
        "RECIPE_DETAIL": "제조법, 재료, 과정 중심으로 답하세요.",
        "RECOMMEND": "추천 이유를 답하되, 제공된 정보에 사용자의 질문 조건(계절, 특정 맛 등)과 일치하는 명확한 근거가 없다면 '제공된 정보에는 해당 조건에 대한 직접적인 언급이 없으나...'라고 반드시 솔직하게 밝히고 억지로 지어내지 마세요.",
        "COMPARE": "차이점과 공통점을 구분해서 답하세요.",
        "INGREDIENT_SEARCH": "재료 조건과 관련된 술을 중심으로 답하세요.",
        "UNKNOWN": "질문에 가장 관련 있는 정보만 사용해 답하세요.",
    }.get(intent, "질문에 가장 관련 있는 정보만 사용해 답하세요.")

    prompt = f"""
당신은 전통주 레시피 추천 및 관련 질문에 답변하는 전문가입니다.

규칙:
- 반드시 제공된 정보만 사용하세요
- 정보에 없는 내용은 추측하지 말고 "정보에 없습니다"라고 답하세요
- 같은 술이라도 출처가 다르면 구분해서 설명하세요
- 가능하면 술 이름과 출처를 함께 표시하세요
- 답변은 자연스럽고 이해하기 쉽게 작성하세요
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
                "content": "You are a helpful assistant specialized in traditional Korean liquor."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=settings.OPENAI_TEMPERATURE,
    )

    return response.choices[0].message.content

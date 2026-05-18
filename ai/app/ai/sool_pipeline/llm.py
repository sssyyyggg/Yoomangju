from openai import OpenAI, OpenAIError
import time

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
    """검색 context 기반 최종 답변 생성함. 실패 시 지수 백오프 재시도 포함."""

    # 1. 의도(Intent)별 답변 방향성 설정 (형식 강제 완화 및 대화형 유도)
    intent_guide = {
        "RECIPE_DETAIL": "제조법, 재료, 과정 중심으로 답변합니다.",
        "RECOMMEND": "후보별 추천 이유와 확인된 제품 정보를 함께 답변합니다.",
        "COMPARE": "두 대상의 제조 기간, 도수 등 구체적 수치 정보를 확인하여 직접 비교한 뒤, 자연스럽고 명확하게 결론을 도출하여 답변합니다.",
        "INGREDIENT_SEARCH": "사용자가 제외를 요청한 재료가 없고, 포함을 요청한 재료가 들어있는지를 확인하여 답변에 명시합니다.",
        "UNKNOWN": "질문과 가장 관련 있는 정보만 사용해 답변합니다.",
    }.get(intent, "질문과 가장 관련 있는 정보만 사용해 답변합니다.")

    # 2. 도메인(현대주/전통주)별 시스템 프롬프트 및 구조 지침 분리
    if domain == SoolDomain.MODERN:
        system_prompt = "You are a helpful assistant specialized in modern Korean liquor products."
        domain_expert = "현대주 제품 정보와 비교, 추천 질문에 답변하는 전문가"
        structure_guide = """
- 현대주 상세 질문이면 `### 제품 정보`, `### 확인된 정보` 순서로 정리합니다.
- 현대주 추천 질문이면 후보마다 제품 정보, 추천 이유, 확인된 정보를 함께 적습니다.
- 현대주 비교 질문이면 기계적인 틀을 깨고 핵심 결론을 먼저 낸 뒤 자연스럽게 비교 포인트를 서술합니다.
""".strip()
    else:
        system_prompt = "You are a helpful assistant specialized in traditional Korean liquor."
        domain_expert = "전통주 레시피와 비교, 설명 질문에 답변하는 전문가"
        structure_guide = "질문에 맞는 핵심 정보만 대화하듯 간결하게 정리합니다. 인위적인 구조화(공통점/차이점 분리 등)는 하지 않습니다."

    # 3. 통합 프롬프트 구성 (제약 조건 엄격화 및 자연스러운 톤 유지)
    prompt = f"""
당신은 {domain_expert}입니다.

규칙:
- 반드시 제공된 정보만 사용합니다.
- 정보에 없는 내용은 추측하지 말고 정보가 없다고 답변합니다.
- **제조 시간/기간이나 속도에 대한 비교 또는 최상급 질문**(예: '뭐가 더 빨리 만들어?', '가장 빠른 게 뭐야?', '기간 비교해줘')에 답할 때는, 답변의 가장 첫 줄에 반드시 각 술의 이름을 '총 소요 기간'(모든 단계를 합산한 총 일수)과 함께 나열하는 비교 요약 선언을 대괄호 `[...]`로 한 줄 작성하십시오. (예: `[비교 요약: 이화주 21일 / 삼해주 114일]` 또는 `[비교 요약: 백로주 10일 / 경면녹파주 10일 / 과하주 10일 / 도화주 21일]`) 그 다음 줄에 무조건 질문에 대한 직접적이고 명확한 속도 기준의 최종 결론(예: "따라서 이화주가 삼해주보다 더 빨리 만들 수 있습니다.")을 작성하며 대답을 이어가십시오. 수치적 팩트(총 소요 일수)가 더 적은 술을 무조건 더 빠르다고 명확하게 서술해야 합니다. (절대로 결론과 상충되는 오답 대상을 더 빠르다고 서술해서는 안 됩니다.)
- **시간/속도 외의 일반적인 비교 및 차이점 질문**(예: '이화주랑 삼해주 비교해줘', '차이가 뭐야?')에 답할 때는, 단순 제조 기간 비교에 매몰되지 마십시오. 두 술의 재료(멥쌀, 찹쌀 등), 전분 가공 형태(구멍떡, 고두밥, 죽 등), 누룩 비율, 양조 횟수(단양주, 이양주) 등 제공된 문헌 정보 상의 다양한 제조 특징과 풍미를 고르게 대조하여 친절한 대화체로 풍부하게 서술하십시오. (이때는 답변 첫 줄의 대괄호 `[...]` 선언을 절대 출력하지 마십시오.)
- **재료 비율이나 비율 계산에 대한 질문**(예: '비율 알려줘', '비율이 어떻게 돼?', '비율 계산해줘')에 답할 때는, 제공된 레시피 정보의 주재료들(멥쌀, 찹쌀, 누룩, 밀가루, 물 등 부재료를 제외한 핵심 술 재료들)을 분석하여, 답변의 가장 첫 줄에 반드시 `[비율 요약: 주재료1:주재료2:주재료3 = 1:비율2:비율3]` (가장 핵심이 되는 주재료의 양을 1로 환산하고 나머지 주재료들의 투입 비율을 소수점 둘째 자리까지 반올림하여 표시하며, 투입량이 없거나 언급이 없으면 0으로 표시) 형식의 한 줄 요약을 대괄호 `[...]`로 작성하십시오. (예: 멥쌀 15,000g, 누룩 3,000g, 물 900ml가 쓰였다면 `[비율 요약: 멥쌀:누룩:물 = 1:0.2:0.06]`과 같이 표시하고, 찹쌀 10,000g, 누룩 5,000g이 쓰이고 물 언급이 없다면 `[비율 요약: 찹쌀:누룩 = 1:0.5]` 또는 `[비율 요약: 찹쌀:누룩:물 = 1:0.5:0]`과 같이 문서에 실제 등장하는 구체적인 주재료 이름들을 기준으로 유연하고 완벽하게 비율 요약 카드를 구성하십시오.) 그 후 다음 줄부터 친절하게 레시피와 계산 과정을 서술하십시오.
- 딱딱한 보고서 형태나 인위적인 카테고리 분할을 지양하고, 친절하고 자연스러운 대화체로 답변합니다.
- 같은 이름의 술이라도 출처가 다르면 구분해서 설명합니다.
- 가능하면 술 이름과 출처를 함께 표시합니다.
- 문헌 간의 사소한 기술적 차이를 인위적인 '차이점' 항목으로 잡지 마십시오.
- 계산이 필요한 경우 계산 과정(더하기, 빼기 등)을 노출하지 말고 최종 결과 값만 사용합니다.
- 마크다운 표(`|`)를 사용하지 않습니다.
- 번호 목록(`1.`, `2.`)을 사용하지 않습니다.
- 필요하다면 `###` 소제목과 `-` 불릿만 제한적으로 사용합니다.
- 디버그 문구(예: confidence, 응답 방식, 검색 근거, 질문 분류)를 출력하지 않습니다.
- 현재 질문 의도: {intent}
- 답변 방향: {intent_guide}
- 출력 구조 지침:
{structure_guide}

[정보]
{context}

[사용자 질문]
{question}
""".strip()

    max_retries = getattr(settings, "LLM_MAX_RETRIES", 3)
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=settings.OPENAI_TEMPERATURE,
            )
            return LLMResult(
                answer=response.choices[0].message.content or "",
                token_usage=_token_usage(response),
            )
        except OpenAIError as exc:
            if attempt == max_retries - 1:
                raise AIServiceError(ErrorCode.UPSTREAM_LLM_ERROR) from exc
            time.sleep(2**attempt)

    return LLMResult(answer="답변을 생성하는 중에 오류가 발생했습니다.")


def _token_usage(response) -> TokenUsage | None:
    """OpenAI 응답에서 토큰 사용량 추출함."""
    if not response.usage:
        return None
    return TokenUsage(
        prompt_tokens=response.usage.prompt_tokens,
        completion_tokens=response.usage.completion_tokens,
        total_tokens=response.usage.total_tokens,
    )
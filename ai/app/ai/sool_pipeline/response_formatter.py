"""사용자 응답과 검색 근거 포맷팅."""

from app.ai.sool_pipeline.types import SoolDomain


class ResponseFormatter:
    @staticmethod
    def direct_recipe(recipe: dict):
        title = recipe.get("title", "제목 없음")
        source = recipe.get("source", "출처 미상")
        content = recipe.get("raw_text", {}).get("trs_text", "내용을 불러올 수 없습니다.")
        return f"### [{source}] {title}\n\n{content}"

    @staticmethod
    def evidence(docs: list):
        lines = ["검색 근거:"]
        for i, doc in enumerate(docs, 1):
            metadata = getattr(doc, "metadata", {})
            title = metadata.get("title", "제목 없음")
            source = metadata.get("source", "출처 미상")
            score = metadata.get("rerank_score", 0.0)
            lines.append(f"{i}. {title} ({source}) [신뢰도: {score:.2f}]")
            
        return "\n".join(lines)

    @staticmethod
    def greeting(domain: str = SoolDomain.TRADITIONAL):
        if domain == SoolDomain.MODERN:
            return "안녕하세요. 현대주 제품 정보, 재료, 비교, 추천 질문에 답변할 수 있습니다."
        return "안녕하세요. 전통주 레시피, 재료, 비교, 추천 질문에 답변할 수 있습니다."

    @staticmethod
    def help(domain: str = SoolDomain.TRADITIONAL):
        if domain == SoolDomain.MODERN:
            return (
                "'현대주 가을과 어울리는 술 추천', '맵쌀 들어간 현대주 찾아줘', "
                "'A랑 B 현대주 차이 알려줘'처럼 질문해주세요."
            )
        return (
            "'이화주 레시피 알려줘', '찹쌀 들어가는 술 추천', "
            "'이화주와 백하주 차이 알려줘'처럼 질문해주세요."
        )

    @staticmethod
    def out_of_domain(domain: str = SoolDomain.TRADITIONAL):
        if domain == SoolDomain.MODERN:
            return "현대주 제품 정보와 관련된 질문에 답변할 수 있습니다."
        return "전통주 레시피와 관련된 질문에 답변할 수 있습니다."

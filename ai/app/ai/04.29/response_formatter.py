"""2026-04-29 CLI 프로토타입 응답 포맷터."""

class ResponseFormatter:
    @staticmethod
    def direct_recipe(recipe):
        title = recipe.get("title", "알 수 없음")
        source = recipe.get("source") or recipe.get("book_name") or "출처 미상"
        content = recipe.get("raw_text", {}).get("trs_text", "내용을 불러올 수 없습니다.")

        return f"### [{source}] {title}\n\n{content}"

    @staticmethod
    def evidence(docs):
        lines = ["📍 검색 근거:"]
        for i, doc in enumerate(docs, 1):
            title = doc.metadata.get("title", "알 수 없음")
            source = doc.metadata.get("source", "출처 미상")
            section = doc.metadata.get("section", "본문")
            score = doc.metadata.get("rerank_score", 0.0)

            lines.append(
                f"{i}. {title} ({source}) - {section} [신뢰도: {score:.2f}]"
            )

        return "\n".join(lines)

    @staticmethod
    def greeting():
        return "안녕하세요! 전통주 레시피, 재료, 비교, 추천 질문을 도와드릴 수 있어요."

    @staticmethod
    def help():
        return (
            "예: '이화주 레시피 알려줘', '찹쌀 들어간 술 추천', "
            "'이화주와 비슷한 술', '두 술 차이 알려줘'처럼 질문해 주세요."
        )

    @staticmethod
    def out_of_domain():
        return "저는 전통주 레시피와 관련된 질문에 답변할 수 있어요."

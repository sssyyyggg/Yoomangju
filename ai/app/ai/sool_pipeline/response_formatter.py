"""사용자 응답과 검색 근거 포맷팅."""


class ResponseFormatter:
    @staticmethod
    def direct_recipe(recipe: dict):
        title = recipe.get("title", "제목 없음")
        source = recipe.get("source") or recipe.get("book_name") or "출처 미상"
        content = recipe.get("raw_text", {}).get("trs_text", "내용을 불러올 수 없습니다.")
        return f"### [{source}] {title}\n\n{content}"

    @staticmethod
    def evidence(docs: list):
        lines = ["검색 근거:"]
        for i, doc in enumerate(docs, 1):
            metadata = getattr(doc, "metadata", {})
            title = metadata.get("title", "제목 없음")
            source = metadata.get("source", "출처 미상")
            section = metadata.get("section", "본문")
            chunk_type = metadata.get("chunk_type", "unknown")
            score = metadata.get("rerank_score", 0.0)
            lines.append(f"{i}. {title} ({source}) - {section} / {chunk_type} [score {score:.2f}]")
        return "\n".join(lines)

    @staticmethod
    def greeting():
        return "안녕하세요. 전통주 레시피, 재료, 비교, 추천 질문에 답변할 수 있습니다."

    @staticmethod
    def help():
        return (
            "'이화주 레시피 알려줘', '찹쌀 들어가는 술 추천', "
            "'이화주와 백하주 차이 알려줘'처럼 질문해주세요."
        )

    @staticmethod
    def out_of_domain():
        return "전통주 레시피와 관련된 질문에 답변할 수 있습니다."

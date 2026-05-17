"""RAG 검색과 분리된 템플릿/fallback 답변 생성."""

from app.ai.sool_pipeline.response_formatter import ResponseFormatter
from app.ai.sool_pipeline.types import AnswerResult, SoolDomain, SoolIntent


class TemplateAnswerService:
    def __init__(self, formatter: ResponseFormatter | None = None):
        self.formatter = formatter or ResponseFormatter()

    def try_template_answer(self, query: str, docs: list, intent: str, domain: str = SoolDomain.TRADITIONAL) -> AnswerResult | None:
        if not self._is_list_style_intent(query, intent):
            return None
        if not self._looks_like_list_request(query):
            return None

        subject = "현대주 후보" if domain == SoolDomain.MODERN else "전통주 후보"
        lines = [f"조건에 맞는 {subject}는 아래와 같습니다."]
        lines.extend(self._doc_lines(docs[:4], preview_len=170))
        evidence = self.formatter.evidence(docs)
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="template",
            llm_called=False,
            evidence=evidence,
        )

    def fallback_answer(self, docs: list, intent: str, domain: str = SoolDomain.TRADITIONAL) -> AnswerResult:
        if not docs:
            missing = "관련 현대주 정보를 찾지 못했습니다." if domain == SoolDomain.MODERN else "관련 정보를 찾지 못했습니다."
            return AnswerResult(
                answer=missing,
                answer_type="no_result",
                llm_called=False,
                evidence="검색 근거: 없음",
            )

        if intent in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH]:
            subject = "현대주 후보" if domain == SoolDomain.MODERN else "전통주 후보"
            lines = [f"조건에 맞는 {subject}는 아래와 같습니다."]
            lines.extend(self._doc_lines(docs[:4], preview_len=160))
        else:
            lines = ["관련성이 높은 현대주 정보를 찾았습니다." if domain == SoolDomain.MODERN else "관련성이 높은 정보를 찾았습니다."]
            for i, doc in enumerate(docs[:3], 1):
                metadata = getattr(doc, "metadata", {})
                title = metadata.get("title", "제목 없음")
                source = metadata.get("source", "출처 미상")
                dropped = metadata.get("dropped_duplicates", 0)
                
                title_display = f"{title} ({source} 외 {dropped}건 문헌 존재)" if dropped > 0 else f"{title} ({source})"
                lines.append(f"\n{i}. **{title_display}**")

        return AnswerResult(
            answer="\n".join(lines),
            answer_type="fallback_template",
            llm_called=False,
            evidence=self.formatter.evidence(docs),
        )

    def should_call_llm(self, intent: str, query: str, docs: list):
        if intent == SoolIntent.UNKNOWN and self._looks_like_list_request(query) and len(docs) >= 2:
            return False
        if intent in [SoolIntent.COMPARE, SoolIntent.UNKNOWN, SoolIntent.RECIPE_DETAIL]:
            return True
        if intent in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH, SoolIntent.SIMPLE_LOOKUP]:
            return False
        return True

    def _is_list_style_intent(self, query: str, intent: str) -> bool:
        if intent in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH, SoolIntent.SIMPLE_LOOKUP]:
            return True
        return intent == SoolIntent.UNKNOWN and self._looks_like_list_request(query)

    @staticmethod
    def _looks_like_list_request(query: str) -> bool:
        q = query or ""
        list_markers = [
            "뭐 있어",
            "알려줘",
            "추천",
            "찾아줘",
            "목록",
            "리스트",
            "어울리는 술",
            "잘 어울리는",
            "같이 마시기 좋은",
            "페어링",
            "잘 맞는",
        ]
        return any(marker in q for marker in list_markers)

    def _doc_lines(self, docs: list, preview_len: int):
        lines = []
        for i, doc in enumerate(docs, 1):
            metadata = getattr(doc, "metadata", {})
            title = metadata.get("title", "제목 없음")
            source = metadata.get("source", "출처 미상")
            dropped = metadata.get("dropped_duplicates", 0)
            
            preview = getattr(doc, "page_content", "").replace("\n", " ").strip()
            preview = preview[:preview_len] + "..." if len(preview) > preview_len else preview
            
            suffix = f" 외 {dropped}건 문헌 존재" if dropped > 0 else ""
            lines.append(f"\n{i}. **{title} ({source}{suffix})**\n   - {preview}")
        return lines

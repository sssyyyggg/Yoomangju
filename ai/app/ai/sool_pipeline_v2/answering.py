"""
답변 계획 및 답변 생성 계층.

담당 역할:
- 질문 해석 및 검색 결과를 바탕으로 답변 전략 선택
- 템플릿 기반 및 LLM 기반 답변 경로 처리
- fallback 포맷팅 로직을 한 곳에 유지

하지 않는 일:
- 질문 해석
- 검색 실행
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from openai import OpenAI, OpenAIError

from app.ai.sool_pipeline_v2.models import (
    AnswerPlan,
    AnswerResult,
    LLMResult,
    QueryType,
    QuestionAnalysis,
    SoolDomain,
    TokenUsage,
    VerificationResult,
)
from app.core.config import settings
from app.core.errors import AIServiceError, ErrorCode


client = OpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL,
)


# --------------------
# 응답 포맷터
# --------------------


class ResponseFormatterV2:
    @staticmethod
    def direct_recipe(recipe: dict, alternate_sources: list[str] | None = None) -> str:
        title = recipe.get("title", "제목 없음")
        source = recipe.get("source") or recipe.get("book_name") or "출처 미상"
        content = recipe.get("raw_text", {}).get("trs_text", "내용을 불러올 수 없습니다.")
        lines = [f"### [{source}] {title}", "", content]
        if alternate_sources:
            preview = ", ".join(alternate_sources[:8])
            remainder = len(alternate_sources) - min(len(alternate_sources), 8)
            tail = f" 외 {remainder}건" if remainder > 0 else ""
            lines.extend(
                [
                    "",
                    f"대표 문헌은 `{source}` 기준입니다.",
                    f"다른 출처도 있습니다: {preview}{tail}",
                ]
            )
        return "\n".join(lines)

    @staticmethod
    def evidence(docs: list) -> str:
        lines = ["검색 근거:"]
        for index, doc in enumerate(docs, 1):
            metadata = getattr(doc, "metadata", {})
            title = metadata.get("title", "제목 없음")
            source = metadata.get("source", "출처 미상")
            score = metadata.get("rerank_score", 0.0)
            lines.append(f"{index}. {title} ({source}) [신뢰도: {score:.2f}]")
        return "\n".join(lines)

    @staticmethod
    def greeting(domain: str = SoolDomain.TRADITIONAL) -> str:
        if domain == SoolDomain.MODERN:
            return "안녕하세요. 현대주 제품 정보, 도수, 양조장, 비교, 추천 질문에 답변할 수 있습니다."
        return "안녕하세요. 전통주 레시피, 재료, 제조법, 비교, 추천 질문에 답변할 수 있습니다."

    @staticmethod
    def help(domain: str = SoolDomain.TRADITIONAL) -> str:
        if domain == SoolDomain.MODERN:
            return (
                "'현대주 도수 낮은 술 추천', '이 제품 양조장 알려줘', "
                "'A와 B 현대주 차이 알려줘'처럼 질문해주세요."
            )
        return (
            "'이화주 빚는 순서 알려줘', '멥쌀 안 들어가는 술 찾아줘', "
            "'이화주 재료 비율 계산해줘'처럼 질문해주세요."
        )

    @staticmethod
    def out_of_domain(domain: str = SoolDomain.TRADITIONAL) -> str:
        if domain == SoolDomain.MODERN:
            return "현대주 제품 정보와 관련된 질문에 답변할 수 있습니다. 예: 현대주 추천, 도수, 성분, 양조장, 페어링 질문을 해주세요."
        return "전통주와 현대주 정보와 관련된 질문에 답변할 수 있습니다. 예: 전통주 추천, 현대주 제품 정보, 재료, 제조법, 비교 질문을 해주세요."

    @staticmethod
    def unknown(domain: str = SoolDomain.TRADITIONAL) -> str:
        if domain == SoolDomain.MODERN:
            return "질문 의도를 정확히 파악하지 못했습니다. 현대주 제품명, 도수, 양조장, 비교, 추천처럼 다시 질문해주세요."
        return "질문 의도를 정확히 파악하지 못했습니다. 술 이름, 재료, 제조법, 비교, 추천처럼 다시 질문해주세요."

    @staticmethod
    def no_result(domain: str = SoolDomain.TRADITIONAL) -> str:
        if domain == SoolDomain.MODERN:
            return "자료에 관련 정보가 존재하지 않습니다. 죄송합니다. 다른 현대주 질문을 해주세요. 예: 제품명, 도수, 성분, 양조장, 페어링, 추천"
        return "자료에 관련 정보가 존재하지 않습니다. 죄송합니다. 다른 전통주 질문을 해주세요. 예: 술 이름, 재료, 문헌, 제조법, 추천"

    @staticmethod
    def ratio_anchor_required() -> str:
        return "어떤 술의 비율을 계산할까요? 기준이 될 술 이름을 먼저 알려주세요."

    @staticmethod
    def sanitize_user_answer(answer: str) -> str:
        sanitized = answer.strip()
        forbidden_prefixes = ("응답 방식:", "검색 근거:", "질문 분류:")
        cleaned_lines: list[str] = []
        for line in sanitized.splitlines():
            stripped = line.strip()
            if not stripped:
                cleaned_lines.append("")
                continue
            if stripped.startswith(forbidden_prefixes) or "confidence=" in stripped:
                continue
            if re.match(r"^\d+\.\s+", stripped):
                cleaned_lines.append(re.sub(r"^\d+\.\s+", "- ", stripped))
                continue
            cleaned_lines.append(line.rstrip())
        sanitized = "\n".join(cleaned_lines)
        sanitized = re.sub(r"\n{3,}", "\n\n", sanitized)
        return sanitized.strip()


# --------------------
# 템플릿 답변
# --------------------


class TemplateAnswerServiceV2:
    def __init__(self, formatter: ResponseFormatterV2 | None = None):
        self.formatter = formatter or ResponseFormatterV2()

    def answer(self, question: str, analysis: QuestionAnalysis, docs: list) -> AnswerResult:
        query_type = analysis.query_type
        domain = analysis.domain

        if not docs:
            if self._is_abv_question(question) and query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
                return AnswerResult(
                    answer="현재 조건에 맞는 후보들에서는 도수 기준에 맞는 술을 찾지 못했습니다.",
                    answer_type="abv_template",
                    llm_called=False,
                    evidence="검색 근거: 없음",
                    timings={},
                )
            if "발효" in question and query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
                return AnswerResult(
                    answer="현재 조건에 맞는 후보들에서는 요청한 발효 기간 기준을 만족하는 술을 찾지 못했습니다.",
                    answer_type="fermentation_template",
                    llm_called=False,
                    evidence="검색 근거: 없음",
                    timings={},
                )
            return AnswerResult(
                answer=self.formatter.no_result(domain=domain),
                answer_type="no_result",
                llm_called=False,
                evidence="검색 근거: 없음",
                timings={},
            )

        if "총 발효 기간" in question:
            return self._total_fermentation_answer(docs, domain)

        if self._is_abv_question(question):
            if query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
                return self._abv_list_answer(docs, domain)
            if query_type == QueryType.COMPARE:
                return self._abv_compare_answer(question, docs, domain)
            if query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL, QueryType.SIMPLE_LOOKUP]:
                return self._abv_detail_answer(docs, domain)

        if "발효" in question and query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
            return self._fermentation_list_answer(docs, domain)

        if query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL] and "포함돼" in question and docs:
            return self._inclusion_answer(docs, domain)

        if query_type == QueryType.INGREDIENT_SEARCH and domain == SoolDomain.MODERN:
            return self._modern_ingredient_answer(docs)

        if domain == SoolDomain.MODERN and query_type == QueryType.RECOMMEND:
            return self._modern_recommend_answer(docs)

        if query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
            subject = "현대주 후보" if domain == SoolDomain.MODERN else "전통주 후보"
            lines = [f"조건에 맞는 {subject}를 정리했습니다."]
            shown_docs = docs[:4]
            lines.extend(self._doc_lines(shown_docs, preview_len=None))
            lines.extend(self._reference_lines(shown_docs))
            return AnswerResult(
                answer="\n".join(lines),
                answer_type="template",
                llm_called=False,
                evidence=self.formatter.evidence(docs),
                timings={},
            )

        if query_type == QueryType.COMPARE:
            return self._compare_fallback(docs, domain)

        if query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL, QueryType.SIMPLE_LOOKUP]:
            return self._detail_fallback(docs, domain)

        return AnswerResult(
            answer="관련성이 높은 정보를 찾았습니다.",
            answer_type="fallback_template",
            llm_called=False,
            evidence=self.formatter.evidence(docs),
        )

    def _compare_fallback(self, docs: list, domain: str) -> AnswerResult:
        if domain == SoolDomain.MODERN:
            return self._modern_compare_answer(docs)
        normalized_docs = self._normalize_compare_docs(docs)
        if len(normalized_docs) < 2:
            return self._compare_insufficient_answer(normalized_docs or docs, domain)

        left = self._doc_features(normalized_docs[0], domain)
        right = self._doc_features(normalized_docs[1], domain)
        conclusion = (
            f"{left['title']} ({left['source']})와 {right['title']} ({right['source']})는 "
            f"{'같은 이름 계열이지만' if left['title'] == right['title'] else '서로 다른 술이지만'} "
            "출처, 재료, 공정 정보를 함께 봐야 차이를 정확히 구분할 수 있습니다."
        )
        lines = [conclusion, "", "### 비교 대상", f"- A: {left['title']} ({left['source']})", f"- B: {right['title']} ({right['source']})"]

        common_points = self._common_points(left, right, domain)
        diff_points = self._difference_points(left, right, domain)

        if common_points:
            lines.append("")
            lines.append("### 공통점")
            lines.extend(f"- {item}" for item in common_points)

        if diff_points:
            lines.append("")
            lines.append("### 차이점")
            lines.extend(f"- {item}" for item in diff_points)
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="compare_template",
            llm_called=False,
            evidence=self.formatter.evidence(normalized_docs[:2]),
            timings={},
        )

    def _compare_insufficient_answer(self, docs: list, domain: str) -> AnswerResult:
        doc = docs[0] if docs else None
        if not doc:
            return AnswerResult(
                answer=self.formatter.no_result(domain=domain),
                answer_type="compare_template",
                llm_called=False,
                evidence="검색 근거: 없음",
                timings={},
            )
        metadata = getattr(doc, "metadata", {})
        title = metadata.get("title", "제목 없음")
        source = metadata.get("source", "출처 미상")
        answer = (
            f"비교를 시도했지만 두 대상이 모두 확인되지는 않았습니다. "
            f"현재는 {title} ({source}) 정보만 찾았습니다. 비교할 다른 술 이름이나 출처를 더 구체적으로 알려주세요."
        )
        return AnswerResult(
            answer=answer,
            answer_type="compare_template",
            llm_called=False,
            evidence=self.formatter.evidence([doc]),
            timings={},
        )

    def _detail_fallback(self, docs: list, domain: str) -> AnswerResult:
        if domain == SoolDomain.MODERN:
            return self._modern_detail_answer(docs)
        top_doc = docs[0]
        top_meta = getattr(top_doc, "metadata", {})
        top_title = top_meta.get("title", "제목 없음")
        top_source = top_meta.get("source", "출처 미상")
        intro = (
            f"{top_title} ({top_source}) 기준으로 확인된 내용을 정리했습니다."
            if domain == SoolDomain.MODERN
            else f"{top_title} ({top_source}) 기준으로 질문과 관련된 내용을 정리했습니다."
        )
        lines = [intro, "", "### 확인된 정보"]
        for doc in docs[:3]:
            metadata = getattr(doc, "metadata", {})
            title = metadata.get("title", "제목 없음")
            source = metadata.get("source", "출처 미상")
            dropped = metadata.get("dropped_duplicates", 0)
            suffix = f" 외 {dropped}건 문헌 존재" if dropped > 0 else ""
            preview = getattr(doc, "page_content", "").replace("\n", " ").strip()[:220]
            lines.append(f"- **{title} ({source}{suffix})**")
            if preview:
                lines.append(f"- 설명: {preview}")
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="detail_template",
            llm_called=False,
            evidence=self.formatter.evidence(docs),
            timings={},
        )

    def _abv_list_answer(self, docs: list, domain: str) -> AnswerResult:
        if domain == SoolDomain.MODERN:
            return self._modern_abv_list_answer(docs)
        subject = "현대주 후보" if domain == SoolDomain.MODERN else "전통주 후보"
        lines = [f"도수 기준으로 볼 수 있는 {subject}를 정리했습니다."]
        ranked = [doc for doc in docs[:5] if self._extract_abv(doc) is not None]
        if not ranked:
            return AnswerResult(
                answer="검색된 후보들에서는 도수 정보를 확인할 수 없었습니다.",
                answer_type="abv_template",
                llm_called=False,
                evidence=self.formatter.evidence(docs[:5]),
                timings={},
            )
        for doc in ranked:
            metadata = getattr(doc, "metadata", {})
            title = metadata.get("title", "제목 없음")
            source = metadata.get("source", "출처 미상")
            abv = self._extract_abv(doc)
            abv_text = f"{abv:g}도" if abv is not None else "도수 정보 없음"
            lines.append(f"- {title} ({source})")
            lines.append(f"- 도수: {abv_text}")
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="abv_template",
            llm_called=False,
            evidence=self.formatter.evidence(ranked),
            timings={},
        )

    def _abv_detail_answer(self, docs: list, domain: str) -> AnswerResult:
        if domain == SoolDomain.MODERN:
            return self._modern_abv_detail_answer(docs)
        doc = docs[0]
        metadata = getattr(doc, "metadata", {})
        title = metadata.get("title", "제목 없음")
        source = metadata.get("source", "출처 미상")
        abv = self._extract_abv(doc)
        if abv is None:
            answer = f"{title} ({source})의 도수 정보는 자료에서 확인되지 않습니다."
        else:
            answer = f"{title} ({source})의 도수는 {abv:g}도입니다."
        return AnswerResult(
            answer=answer,
            answer_type="abv_detail_template",
            llm_called=False,
            evidence=self.formatter.evidence(docs[:1]),
            timings={},
        )

    def _abv_compare_answer(self, question: str, docs: list, domain: str) -> AnswerResult:
        if domain == SoolDomain.MODERN:
            return self._modern_abv_compare_answer(question, docs)
        ranked = [doc for doc in docs[:4] if self._extract_abv(doc) is not None]
        if not ranked:
            return AnswerResult(
                answer="비교 대상들에서 도수 정보를 확인할 수 없어 도수 기준 비교를 진행하지 못했습니다.",
                answer_type="abv_compare_template",
                llm_called=False,
                evidence=self.formatter.evidence(docs[:4]),
                timings={},
            )
        winner = ranked[0]
        winner_meta = getattr(winner, "metadata", {})
        if "낮은" in question:
            summary = f"{winner_meta.get('title', '제목 없음')} 쪽이 더 낮은 도수입니다."
        elif "높은" in question:
            summary = f"{winner_meta.get('title', '제목 없음')} 쪽이 더 높은 도수입니다."
        else:
            summary = "비교 대상의 도수 정보를 정리했습니다."
        lines = [summary, "", "### 도수 비교"]
        for doc in ranked:
            metadata = getattr(doc, "metadata", {})
            title = metadata.get("title", "제목 없음")
            source = metadata.get("source", "출처 미상")
            abv = self._extract_abv(doc)
            lines.append(f"- {title} ({source}): {abv:g}도")
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="abv_compare_template",
            llm_called=False,
            evidence=self.formatter.evidence(ranked),
            timings={},
        )

    def _fermentation_list_answer(self, docs: list, domain: str) -> AnswerResult:
        subject = "현대주 후보" if domain == SoolDomain.MODERN else "전통주 후보"
        lines = [f"발효 기간 기준으로 볼 수 있는 {subject}를 정리했습니다."]
        ranked = []
        for doc in docs[:5]:
            total_days = self._extract_total_fermentation_days(doc)
            if total_days is None:
                continue
            ranked.append((doc, total_days))
        if not ranked:
            return AnswerResult(
                answer="검색된 후보들에서는 발효 기간 정보를 확인할 수 없었습니다.",
                answer_type="fermentation_template",
                llm_called=False,
                evidence=self.formatter.evidence(docs[:5]),
                timings={},
            )
        for doc, total_days in ranked:
            metadata = getattr(doc, "metadata", {})
            title = metadata.get("title", "제목 없음")
            source = metadata.get("source", "출처 미상")
            lines.append(f"- {title} ({source})")
            lines.append(f"- 총 발효 기간: {total_days}일")
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="fermentation_template",
            llm_called=False,
            evidence=self.formatter.evidence([doc for doc, _ in ranked]),
            timings={},
        )

    def _total_fermentation_answer(self, docs: list, domain: str) -> AnswerResult:
        doc = docs[0]
        metadata = getattr(doc, "metadata", {})
        title = metadata.get("title", "제목 없음")
        source = metadata.get("source", "출처 미상")
        content = getattr(doc, "page_content", "") or ""
        day_matches = re.findall(r"발효[:\s]*([0-9]+)일", content)
        if not day_matches:
            return AnswerResult(
                answer=f"{title} ({source})의 총 발효 기간은 자료에서 명확히 계산되지 않습니다.",
                answer_type="fermentation_total_template",
                llm_called=False,
                evidence=self.formatter.evidence(docs[:1]),
                timings={},
            )
        total_days = sum(int(value) for value in day_matches)
        steps = ", ".join(f"{value}일" for value in day_matches)
        answer = f"{title} ({source})의 총 발효 기간은 {total_days}일입니다. 계산 근거: {steps}"
        return AnswerResult(
            answer=answer,
            answer_type="fermentation_total_template",
            llm_called=False,
            evidence=self.formatter.evidence(docs[:1]),
            timings={},
        )

    def _inclusion_answer(self, docs: list, domain: str) -> AnswerResult:
        doc = docs[0]
        metadata = getattr(doc, "metadata", {})
        title = metadata.get("title", "제목 없음")
        source = metadata.get("source", "출처 미상")
        answer = f"네, {title} ({source})도 조건에 포함됩니다."
        return AnswerResult(
            answer=answer,
            answer_type="inclusion_template",
            llm_called=False,
            evidence=self.formatter.evidence(docs[:1]),
            timings={},
        )

    def _modern_ingredient_answer(self, docs: list) -> AnswerResult:
        lines = ["조건에 맞는 현대주 후보를 정리했습니다."]
        for doc in docs[:4]:
            profile = self._modern_profile(doc)
            match_level = (getattr(doc, "metadata", {}) or {}).get("match_level")
            match_reason = (getattr(doc, "metadata", {}) or {}).get("match_reason")
            lines.append("")
            lines.append(f"- **{profile['title']}**")
            lines.append(f"- 출처: {profile['source']}")
            lines.append(f"- 성분: {profile['ingredients_text']}")
            if match_level in ["similar", "weak"]:
                lines.append("- 질문 조건과 일치하는 근거가 약해 유사 후보로만 추천드리니 참고 부탁드립니다.")
            if match_reason:
                lines.append(f"- 매칭 근거: {match_reason}")
            if profile["description"]:
                lines.append(f"- 제품 정보: {profile['description']}")
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="modern_ingredient_template",
            llm_called=False,
            evidence=self.formatter.evidence(docs[:4]),
            timings={},
        )

    def _modern_detail_answer(self, docs: list) -> AnswerResult:
        profile = self._modern_profile(docs[0])
        direct = self._modern_detail_direct_answer(profile)
        lines = [direct, "", "### 제품 정보"]
        lines.append(f"- 제품명: {profile['title']}")
        lines.append(f"- 양조장: {profile['source']}")
        if profile["description"]:
            lines.append(f"- 설명: {profile['description']}")
        lines.append("")
        lines.append("### 확인된 정보")
        lines.append(f"- 도수: {profile['abv_text']}")
        lines.append(f"- 성분: {profile['ingredients_text']}")
        if profile["style"]:
            lines.append(f"- 스타일: {profile['style']}")
        if profile["pairing"]:
            lines.append(f"- 페어링: {profile['pairing']}")
        if profile["special_note"]:
            lines.append(f"- 특징: {profile['special_note']}")
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="modern_detail_template",
            llm_called=False,
            evidence=self.formatter.evidence(docs[:1]),
            timings={},
        )

    def _modern_recommend_answer(self, docs: list) -> AnswerResult:
        lines = ["조건에 맞는 현대주 후보를 출처 기준으로 정리했습니다."]
        for doc in docs[:4]:
            profile = self._modern_profile(doc)
            match_level = (getattr(doc, "metadata", {}) or {}).get("match_level")
            match_reason = (getattr(doc, "metadata", {}) or {}).get("match_reason")
            lines.append("")
            lines.append(f"- **{profile['title']}**")
            lines.append(f"- 출처: {profile['source']}")
            lines.append(f"- 성분: {profile['ingredients_text']}")
            if match_level in ["similar", "weak"]:
                lines.append("- 질문 조건과 일치하는 근거가 약해 유사 후보로만 추천드리니 참고 부탁드립니다.")
            if match_reason:
                lines.append(f"- 매칭 근거: {match_reason}")
            lines.append(f"- 제품 정보: {profile['description']}")
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="modern_recommend_template",
            llm_called=False,
            evidence=self.formatter.evidence(docs[:4]),
            timings={},
        )

    def _modern_compare_answer(self, docs: list) -> AnswerResult:
        normalized_docs = self._normalize_compare_docs(docs)
        if len(normalized_docs) < 2:
            return self._compare_insufficient_answer(normalized_docs or docs, SoolDomain.MODERN)

        left = self._modern_profile(normalized_docs[0])
        right = self._modern_profile(normalized_docs[1])
        lines = [
            f"{left['title']} ({left['source']})와 {right['title']} ({right['source']})의 공통점과 차이점을 정리했습니다.",
            "",
            "### 비교 대상",
            f"- A: {left['title']} ({left['source']})",
            f"- B: {right['title']} ({right['source']})",
            "",
            "### 공통점",
        ]
        common_points = self._modern_common_points(left, right)
        lines.extend(f"- {item}" for item in common_points)
        lines.append("")
        lines.append("### 차이점")
        diff_points = self._modern_difference_points(left, right)
        lines.extend(f"- {item}" for item in diff_points)
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="modern_compare_template",
            llm_called=False,
            evidence=self.formatter.evidence(normalized_docs[:2]),
            timings={},
        )

    def _modern_abv_detail_answer(self, docs: list) -> AnswerResult:
        profile = self._modern_profile(docs[0])
        lines = [f"{profile['title']} ({profile['source']})의 도수는 {profile['abv_text']}입니다.", "", "### 제품 정보"]
        lines.append(f"- 설명: {profile['description']}")
        lines.append(f"- 성분: {profile['ingredients_text']}")
        if profile["special_note"]:
            lines.append(f"- 특징: {profile['special_note']}")
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="modern_abv_detail_template",
            llm_called=False,
            evidence=self.formatter.evidence(docs[:1]),
            timings={},
        )

    def _modern_abv_list_answer(self, docs: list) -> AnswerResult:
        ranked = [doc for doc in docs[:5] if self._extract_abv(doc) is not None]
        if not ranked:
            return AnswerResult(
                answer="검색된 후보들에서는 도수 정보를 확인할 수 없었습니다.",
                answer_type="modern_abv_template",
                llm_called=False,
                evidence=self.formatter.evidence(docs[:5]),
                timings={},
            )
        lines = ["도수 기준으로 볼 수 있는 현대주 후보를 정리했습니다."]
        for doc in ranked:
            profile = self._modern_profile(doc)
            lines.append("")
            lines.append(f"- **{profile['title']} ({profile['source']})**")
            lines.append(f"- 도수: {profile['abv_text']}")
            lines.append(f"- 제품 정보: {profile['description']}")
            lines.append(f"- 성분/특징: {self._modern_signature(profile)}")
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="modern_abv_template",
            llm_called=False,
            evidence=self.formatter.evidence(ranked),
            timings={},
        )

    def _modern_abv_compare_answer(self, question: str, docs: list) -> AnswerResult:
        ranked = [doc for doc in docs[:4] if self._extract_abv(doc) is not None]
        if not ranked:
            return AnswerResult(
                answer="비교 대상들에서 도수 정보를 확인할 수 없어 도수 기준 비교를 진행하지 못했습니다.",
                answer_type="modern_abv_compare_template",
                llm_called=False,
                evidence=self.formatter.evidence(docs[:4]),
                timings={},
            )
        profiles = [self._modern_profile(doc) for doc in ranked[:2]]
        if "낮은" in question:
            summary = f"{profiles[0]['title']} 쪽이 더 낮은 도수입니다."
        elif "높은" in question:
            summary = f"{profiles[0]['title']} 쪽이 더 높은 도수입니다."
        else:
            summary = "비교 대상의 도수 정보를 정리했습니다."
        lines = [summary, "", "### 도수 비교"]
        for profile in profiles:
            lines.append(f"- {profile['title']} ({profile['source']}): {profile['abv_text']}")
            lines.append(f"- 제품 정보: {profile['description']}")
            if profile["special_note"]:
                lines.append(f"- 특징: {profile['special_note']}")
        return AnswerResult(
            answer="\n".join(lines),
            answer_type="modern_abv_compare_template",
            llm_called=False,
            evidence=self.formatter.evidence(ranked[:2]),
            timings={},
        )

    def _modern_profile(self, doc) -> dict[str, str]:
        metadata = getattr(doc, "metadata", {}) or {}
        content = getattr(doc, "page_content", "") or ""
        title = metadata.get("title", "제목 없음")
        source = metadata.get("source", "출처 미상")
        description = self._extract_labeled_text(content, ["제품 설명"]) or self._fallback_modern_description(content)
        ingredients_text = self._extract_ingredient_text(doc) or metadata.get("ingredients") or "성분 정보 없음"
        abv = self._extract_abv(doc)
        abv_text = f"{abv:g}도" if abv is not None else "도수 정보 없음"
        style = self._extract_labeled_text(content, ["스타일", "타입"])
        pairing = self._extract_labeled_text(content, ["페어링", "안주", "어울리는 음식"])
        special_note = self._extract_labeled_text(content, ["특이 사항", "특징"])
        return {
            "title": str(title),
            "source": str(source),
            "description": description.strip() or "제품 설명이 확인되지 않습니다.",
            "ingredients_text": str(ingredients_text).strip() or "성분 정보 없음",
            "abv_text": abv_text,
            "style": (style or "").strip(),
            "pairing": (pairing or "").strip(),
            "special_note": (special_note or "").strip(),
        }

    @staticmethod
    def _extract_labeled_text(content: str, labels: list[str]) -> str | None:
        for label in labels:
            match = re.search(rf"{re.escape(label)}[:\s]*([^\n]+)", content)
            if match:
                value = match.group(1).strip(" -")
                if value:
                    return value
        return None

    @staticmethod
    def _fallback_modern_description(content: str) -> str:
        metadata_labels = (
            "제품명",
            "양조장",
            "성분",
            "도수",
            "특이 사항",
            "특징",
            "데이터셋",
        )
        visible_parts: list[str] = []
        for line in content.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            if any(stripped.startswith(f"{label}:") for label in metadata_labels):
                continue
            visible_parts.append(stripped)
        fallback = " ".join(visible_parts).strip()
        if fallback:
            return fallback
        return "제품 설명이 확인되지 않습니다."

    def _modern_detail_direct_answer(self, profile: dict[str, str]) -> str:
        detail_parts = [f"도수는 {profile['abv_text']}입니다.", f"양조장은 {profile['source']}입니다."]
        if profile["special_note"]:
            detail_parts.append(f"특징으로는 {profile['special_note']}가 확인됩니다.")
        return f"{profile['title']}에 대해 확인된 핵심 정보는 다음과 같습니다. " + " ".join(detail_parts)

    def _modern_recommend_reason(self, profile: dict[str, str]) -> str:
        reasons = []
        if profile["description"] and profile["description"] != "제품 설명이 확인되지 않습니다.":
            reasons.append(profile["description"])
        if profile["style"]:
            reasons.append(f"스타일은 {profile['style']}입니다.")
        if profile["pairing"]:
            reasons.append(f"페어링 정보로는 {profile['pairing']}가 확인됩니다.")
        if not reasons:
            reasons.append(f"도수는 {profile['abv_text']}이고, 성분 정보는 {profile['ingredients_text']}입니다.")
        return " ".join(reasons[:3])

    def _modern_common_points(self, left: dict[str, str], right: dict[str, str]) -> list[str]:
        points: list[str] = []
        if left["source"] == right["source"]:
            points.append(f"두 제품 모두 `{left['source']}`에서 만든 현대주입니다.")
        else:
            points.append("두 제품 모두 현대주 데이터셋에서 확인된 제품입니다.")
        if left["ingredients_text"] == right["ingredients_text"] and left["ingredients_text"] != "성분 정보 없음":
            points.append(f"성분 정보는 둘 다 `{left['ingredients_text']}`로 같습니다.")
        if left["style"] and right["style"] and left["style"] == right["style"]:
            points.append(f"스타일은 둘 다 `{left['style']}`로 확인됩니다.")
        if not points:
            points.append("두 제품 모두 도수, 성분, 제품 설명을 기준으로 비교할 수 있습니다.")
        return points

    def _modern_difference_points(self, left: dict[str, str], right: dict[str, str]) -> list[str]:
        points: list[str] = []
        if left["source"] != right["source"]:
            points.append(f"양조장은 각각 `{left['source']}`와 `{right['source']}`로 다릅니다.")
        if left["abv_text"] != right["abv_text"]:
            points.append(f"도수는 A가 {left['abv_text']}, B가 {right['abv_text']}입니다.")
        if left["ingredients_text"] != right["ingredients_text"]:
            points.append(f"성분 정보는 A가 `{left['ingredients_text']}`, B가 `{right['ingredients_text']}`입니다.")
        if left["special_note"] or right["special_note"]:
            points.append(
                f"특징은 A가 `{left['special_note'] or '정보 없음'}`, "
                f"B가 `{right['special_note'] or '정보 없음'}`으로 구분됩니다."
            )
        if left["description"] != right["description"]:
            points.append(f"제품 설명도 서로 달라 마시는 느낌과 추천 상황이 다를 수 있습니다.")
        if not points:
            points.append("현재 확인된 요약 정보만으로는 뚜렷한 차이가 적습니다.")
        return points

    def _modern_signature(self, profile: dict[str, str]) -> str:
        parts = []
        if profile["ingredients_text"] != "성분 정보 없음":
            parts.append(profile["ingredients_text"])
        if profile["special_note"]:
            parts.append(profile["special_note"])
        if profile["style"]:
            parts.append(f"스타일 {profile['style']}")
        return ", ".join(parts[:3]) if parts else "확인 가능한 부가 정보가 많지 않습니다."

    @staticmethod
    def _doc_lines(docs: list, preview_len: int | None = None) -> list[str]:
        lines = []
        for doc in docs:
            metadata = getattr(doc, "metadata", {})
            title = metadata.get("title", "제목 없음")
            source = metadata.get("source", "출처 미상")
            dropped = metadata.get("dropped_duplicates", 0)
            suffix = f" 외 {dropped}건 문헌 존재" if dropped > 0 else ""
            preview = getattr(doc, "page_content", "").replace("\n", " ").strip()
            if preview_len is not None:
                preview = preview[:preview_len] + "..." if len(preview) > preview_len else preview
            description = TemplateAnswerServiceV2._parse_doc_description(preview)
            lines.append("")
            lines.append(f"- **{title} ({source}{suffix})**")
            if description.get("name"):
                lines.append(f"- 술 이름: {description['name']}")
            if description.get("content"):
                lines.append(f"- 내용: {description['content']}")
            lines.append(f"- 출처: {description.get('source') or source}")
        return lines

    @staticmethod
    def _format_doc_description(content: str) -> str:
        content = re.sub(r"\s+", " ", content).strip()
        content = re.sub(r"\s*(술 이름|출처|내용):\s*", r"\n\1: ", content)
        content = content.lstrip()
        return "\n".join(line.strip() for line in content.splitlines() if line.strip())

    @staticmethod
    def _parse_doc_description(content: str) -> dict[str, str]:
        formatted = TemplateAnswerServiceV2._format_doc_description(content)
        result = {"name": "", "source": "", "content": formatted}
        current_key = None
        values = {"술 이름": [], "출처": [], "내용": []}
        for line in formatted.splitlines():
            matched = re.match(r"^(술 이름|출처|내용):\s*(.*)$", line)
            if matched:
                current_key = matched.group(1)
                values[current_key].append(matched.group(2).strip())
            elif current_key:
                values[current_key].append(line.strip())
        if any(values.values()):
            result["name"] = " ".join(values["술 이름"]).strip()
            result["source"] = " ".join(values["출처"]).strip()
            result["content"] = " ".join(values["내용"]).strip()
        return result

    @staticmethod
    def _reference_lines(docs: list) -> list[str]:
        references = []
        for doc in docs:
            source = (getattr(doc, "metadata", {}) or {}).get("source")
            if source and source not in references:
                references.append(source)
        if not references:
            return []
        return ["", "[참고]", *[f"- {source}" for source in references]]

    @staticmethod
    def _is_abv_question(question: str) -> bool:
        return (
            "도수" in question
            or "저도수" in question
            or "낮은 쪽" in question
            or "높은 쪽" in question
            or bool(re.search(r"\d+\s*도(?:대)?", question))
        )

    @staticmethod
    def _extract_abv(doc) -> float | None:
        metadata = getattr(doc, "metadata", {}) or {}
        for key in ("abv", "alcohol", "alcohol_content", "degree"):
            value = metadata.get(key)
            if value is None:
                continue
            try:
                return float(value)
            except (TypeError, ValueError):
                pass
        content = getattr(doc, "page_content", "") or ""
        match = re.search(r"도수[:\s]*([0-9]+(?:\.[0-9]+)?)", content)
        if not match:
            return None
        try:
            return float(match.group(1))
        except ValueError:
            return None

    @staticmethod
    def _extract_total_fermentation_days(doc) -> int | None:
        content = getattr(doc, "page_content", "") or ""
        matches = re.findall(r"발효[:\s]*([0-9]+)일", content)
        if not matches:
            return None
        return sum(int(value) for value in matches)

    @staticmethod
    def _extract_ingredient_text(doc) -> str | None:
        content = getattr(doc, "page_content", "") or ""
        match = re.search(r"성분[:\s]*([^도특]+?)(?:도수|특이 사항|데이터셋|$)", content)
        if match:
            return match.group(1).strip(" -")
        return None

    def _normalize_compare_docs(self, docs: list) -> list:
        normalized = []
        seen: set[tuple[str, str]] = set()
        for doc in docs:
            metadata = getattr(doc, "metadata", {})
            key = (metadata.get("title", ""), metadata.get("source", ""))
            if key in seen:
                continue
            seen.add(key)
            normalized.append(doc)
        return normalized

    def _common_points(self, left, right, domain: str) -> list[str]:
        points: list[str] = []
        if left["title"] == right["title"]:
            points.append(f"두 대상 모두 `{left['title']}` 계열로 조회되었습니다.")
        if left["domain"] == right["domain"]:
            points.append(f"두 대상 모두 {'현대주' if domain == SoolDomain.MODERN else '전통주'} 데이터셋에 속합니다.")
        shared_ingredients = sorted(left["ingredients"] & right["ingredients"])
        if shared_ingredients:
            points.append(f"공통 재료로 {', '.join(shared_ingredients[:5])}가 확인됩니다.")
        if left["abv"] is not None and right["abv"] is not None and abs(left["abv"] - right["abv"]) < 0.5:
            points.append(f"도수는 둘 다 비슷한 수준으로 약 {left['abv']:g}도 안팎입니다.")
        if left["fermentation"] and right["fermentation"] and left["fermentation"] == right["fermentation"]:
            points.append(f"발효 기간 표현은 둘 다 `{left['fermentation']}`로 동일합니다.")
        return points

    def _difference_points(self, left, right, domain: str) -> list[str]:
        points: list[str] = []
        if left["source"] != right["source"]:
            points.append(f"출처가 각각 `{left['source']}`와 `{right['source']}`로 다릅니다.")
        left_only = sorted(left["ingredients"] - right["ingredients"])
        right_only = sorted(right["ingredients"] - left["ingredients"])
        if left_only or right_only:
            detail = []
            if left_only:
                detail.append(f"A에만 {', '.join(left_only[:4])}")
            if right_only:
                detail.append(f"B에만 {', '.join(right_only[:4])}")
            points.append("재료 차이: " + ", ".join(detail))
        if left["abv"] is not None and right["abv"] is not None and left["abv"] != right["abv"]:
            points.append(f"도수는 A가 {left['abv']:g}도, B가 {right['abv']:g}도입니다.")
        if left["fermentation"] and right["fermentation"] and left["fermentation"] != right["fermentation"]:
            points.append(f"발효 기간 표현은 A가 `{left['fermentation']}`, B가 `{right['fermentation']}`로 다릅니다.")
        if not points:
            points.append("검색된 요약 정보만으로는 뚜렷한 차이점이 충분히 드러나지 않습니다.")
        return points

    def _doc_features(self, doc, domain: str) -> dict[str, Any]:
        metadata = getattr(doc, "metadata", {}) or {}
        content = getattr(doc, "page_content", "") or ""
        ingredient_matches = set(re.findall(r"([가-힣A-Za-z]+)\s*[: ]\s*\d+(?:,\d{3})*(?:\.\d+)?\s*(?:g|kg|ml|L|리터)", content))
        fermentation_match = re.search(r"발효[: ]\s*([0-9]+일)", content)
        return {
            "title": metadata.get("title", "제목 없음"),
            "source": metadata.get("source", "출처 미상"),
            "domain": domain,
            "ingredients": ingredient_matches,
            "abv": self._extract_abv(doc),
            "fermentation": fermentation_match.group(1) if fermentation_match else None,
        }



# --------------------
# 비율 계산기
# --------------------


class RatioCalculationService:
    WATER_PATTERN = re.compile(r".*(물|정제수|냉수|찬물|정화수|쌀뜨물|장류수|약수).*")
    GRAIN_PATTERN = re.compile(r".*(쌀|보리|밀|수수|조|기장|옥수수|율무|메밀|녹두|콩|팥|밤|고구마).*")
    NURUK_PATTERN = re.compile(r".*(누룩|백효|진국|백국|효모|곡자|국자|이화곡).*")
    USER_AMOUNT_PATTERNS = [
        re.compile(r"(?P<name>[가-힣A-Za-z0-9·]+)\s*(?P<amount>\d+(?:\.\d+)?)\s*(?P<unit>kg|g|그램|ml|l|L|리터)"),
        re.compile(r"(?P<amount>\d+(?:\.\d+)?)\s*(?P<unit>kg|g|그램|ml|l|L|리터)\s*(?P<name>[가-힣A-Za-z0-9·]+)"),
    ]

    def calculate(self, question: str, recipe: dict) -> AnswerResult:
        original_ingredients = self._extract_original_ingredients(recipe)
        if not original_ingredients:
            return AnswerResult(
                answer="원본 레시피의 재료 구조를 읽을 수 없어 비율 계산을 진행하지 못했습니다.",
                answer_type="ratio_unavailable",
                llm_called=False,
                evidence=None,
                timings={},
            )

        user_inputs = self._extract_user_ingredients(question, original_ingredients)
        if not user_inputs:
            return AnswerResult(
                answer="질문에서 재료명과 수량을 함께 찾지 못했습니다. 예: '찹쌀 1000g, 물 1500ml, 누룩 80g 비율 계산해줘'",
                answer_type="ratio_unavailable",
                llm_called=False,
                evidence=None,
                timings={},
            )

        if len(user_inputs) == 1:
            return self._calculate_scaled_recipe(recipe, original_ingredients, user_inputs[0])

        original_totals = self._aggregate_amounts(original_ingredients)
        user_totals = self._aggregate_amounts(user_inputs)
        missing = self._find_missing_ingredients(original_ingredients, user_inputs)
        estimated_abv = self._calculate_estimated_abv(user_totals["grain"], user_totals["water"])
        status = self._determine_status(original_totals, user_totals, missing)

        answer = self._build_ratio_answer(
            recipe=recipe,
            original_ingredients=original_ingredients,
            user_inputs=user_inputs,
            original_totals=original_totals,
            user_totals=user_totals,
            missing=missing,
            estimated_abv=estimated_abv,
            status=status,
        )
        return AnswerResult(
            answer=answer,
            answer_type="ratio_template",
            llm_called=False,
            evidence=None,
            timings={},
        )

    def _calculate_scaled_recipe(
        self,
        recipe: dict,
        original_ingredients: list[dict[str, Any]],
        anchor_input: dict[str, Any],
    ) -> AnswerResult:
        anchor_name = anchor_input["name"]
        anchor_original = next(
            (
                item for item in original_ingredients
                if anchor_name in item["name"] or item["name"] in anchor_name
            ),
            None,
        )
        if not anchor_original or not anchor_original.get("amount"):
            return AnswerResult(
                answer="입력한 재료를 원본 레시피 재료와 정확히 매핑하지 못했습니다. 기준이 될 술 이름과 재료명을 함께 알려주세요.",
                answer_type="ratio_unavailable",
                llm_called=False,
                evidence=None,
                timings={},
            )

        scale_factor = anchor_input["amount"] / float(anchor_original["amount"])
        title = recipe.get("title", "이 레시피")
        source = recipe.get("source") or recipe.get("book_name") or "출처 미상"

        lines = [f"`{title}` ({source}) 기준으로 `{anchor_name}` 양에 맞춰 전체 재료를 환산했습니다."]
        lines.append("")
        lines.append(f"- 기준 재료: {anchor_original['name']}")
        lines.append(f"- 원본 양: {float(anchor_original['amount']):.1f}")
        lines.append(f"- 입력 양: {anchor_input['amount']:.1f}")
        lines.append(f"- 스케일 배수: {scale_factor:.3f}")
        lines.append("")
        lines.append("권장 재료 양")
        for item in original_ingredients:
            original_amount = float(item["amount"]) if item.get("amount") is not None else 0.0
            if original_amount <= 0:
                lines.append(f"- {item['name']}: 수량 미상")
                continue
            scaled_amount = original_amount * scale_factor
            lines.append(f"- {item['name']}: {scaled_amount:.1f}")

        return AnswerResult(
            answer="\n".join(lines),
            answer_type="ratio_scale_template",
            llm_called=False,
            evidence=None,
            timings={},
        )

    def _extract_original_ingredients(self, recipe: dict) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        seen_keys: set[tuple[str, float]] = set()
        process = recipe.get("process") or recipe.get("processes") or []

        for step in process:
            ingredients = step.get("ingredients") or step.get("ingredientDetails") or []
            for detail in ingredients:
                name = str(detail.get("name") or "").strip()
                amount = self._to_float(detail.get("amount"))
                if not name or amount is None:
                    continue
                key = (name, amount)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                collected.append({"name": name, "amount": amount})

        if collected:
            return collected

        for name in recipe.get("ingredientNames") or recipe.get("ingredient_names") or []:
            normalized = str(name).strip()
            if normalized:
                collected.append({"name": normalized, "amount": 0.0})
        return collected

    def _extract_user_ingredients(self, question: str, original_ingredients: list[dict[str, Any]]) -> list[dict[str, Any]]:
        original_names = [item["name"] for item in original_ingredients]
        parsed: list[dict[str, Any]] = []

        for pattern in self.USER_AMOUNT_PATTERNS:
            for match in pattern.finditer(question):
                raw_name = match.group("name")
                amount = self._normalize_amount(match.group("amount"), match.group("unit"))
                mapped_name = self._map_user_ingredient_name(raw_name, original_names)
                parsed.append(
                    {
                        "name": mapped_name or raw_name,
                        "amount": amount,
                    }
                )

        deduped: dict[str, float] = {}
        for item in parsed:
            deduped[item["name"]] = deduped.get(item["name"], 0.0) + item["amount"]

        return [{"name": name, "amount": amount} for name, amount in deduped.items()]

    def _aggregate_amounts(self, ingredients: list[dict[str, Any]]) -> dict[str, float]:
        grain = 0.0
        water = 0.0
        nuruk = 0.0
        for ingredient in ingredients:
            name = ingredient["name"]
            amount = self._to_float(ingredient["amount"]) or 0.0
            if self._is_water(name):
                water += amount
            elif self._is_grain(name):
                grain += amount
            elif self._is_nuruk(name):
                nuruk += amount
        return {"grain": grain, "water": water, "nuruk": nuruk}

    def _find_missing_ingredients(self, original_ingredients: list[dict[str, Any]], user_ingredients: list[dict[str, Any]]) -> list[str]:
        user_names = [item["name"] for item in user_ingredients]
        missing = []
        for original in original_ingredients:
            original_name = original["name"]
            is_provided = any(
                user_name in original_name or original_name in user_name
                for user_name in user_names
            )
            if not is_provided:
                missing.append(original_name)
        return missing

    def _determine_status(
        self,
        original_totals: dict[str, float],
        user_totals: dict[str, float],
        missing: list[str],
    ) -> str:
        if missing:
            return "INGREDIENT_MISSING"
        if user_totals["grain"] == 0:
            return "GRAIN_SHORTAGE"

        original_grain = original_totals["grain"]
        original_water = original_totals["water"]
        original_nuruk = original_totals["nuruk"]
        user_grain = user_totals["grain"]
        user_water = user_totals["water"]
        user_nuruk = user_totals["nuruk"]

        if original_grain > 0:
            original_water_ratio = original_water / original_grain if original_grain else 0.0
            original_nuruk_ratio = original_nuruk / original_grain if original_grain else 0.0
            user_water_ratio = user_water / user_grain if user_grain else 0.0
            user_nuruk_ratio = user_nuruk / user_grain if user_grain else 0.0

            if original_water_ratio > 0:
                if user_water_ratio > original_water_ratio * 1.5:
                    return "WATER_EXCESS"
                if user_water_ratio < original_water_ratio * 0.7:
                    return "WATER_SHORTAGE"
            if original_nuruk_ratio > 0:
                if user_nuruk_ratio > original_nuruk_ratio * 2.0:
                    return "NURUK_EXCESS"
                if user_nuruk_ratio < original_nuruk_ratio * 0.5:
                    return "NURUK_SHORTAGE"

        return "PERFECT_BALANCE"

    def _build_ratio_answer(
        self,
        recipe: dict,
        original_ingredients: list[dict[str, Any]],
        user_inputs: list[dict[str, Any]],
        original_totals: dict[str, float],
        user_totals: dict[str, float],
        missing: list[str],
        estimated_abv: str,
        status: str,
    ) -> str:
        title = recipe.get("title", "이 레시피")
        source = recipe.get("source") or recipe.get("book_name") or "출처 미상"
        original_water_ratio = self._safe_ratio(original_totals["water"], original_totals["grain"])
        original_nuruk_ratio = self._safe_ratio(original_totals["nuruk"], original_totals["grain"])
        user_water_ratio = self._safe_ratio(user_totals["water"], user_totals["grain"])
        user_nuruk_ratio = self._safe_ratio(user_totals["nuruk"], user_totals["grain"])

        lines = [f"`{title}` ({source}) 기준으로 비율을 계산했습니다."]
        lines.append("")
        lines.append("입력한 재료")
        for item in user_inputs:
            lines.append(f"- {item['name']}: {item['amount']:.1f}")

        lines.append("")
        lines.append("원본 대비 비율")
        lines.append(f"- 원본 물/곡물 비율: {original_water_ratio:.2f}")
        lines.append(f"- 입력 물/곡물 비율: {user_water_ratio:.2f}")
        lines.append(f"- 원본 누룩/곡물 비율: {original_nuruk_ratio:.2f}")
        lines.append(f"- 입력 누룩/곡물 비율: {user_nuruk_ratio:.2f}")

        if missing:
            lines.append("")
            lines.append(f"빠진 재료: {', '.join(missing)}")

        lines.append("")
        lines.append(f"예상 도수: {estimated_abv}")
        lines.append(f"판정: {self._status_message(status)}")

        if original_ingredients:
            lines.append("")
            lines.append("원본 레시피에서 읽은 재료")
            for item in original_ingredients[:10]:
                amount_display = f"{item['amount']:.1f}" if item["amount"] else "수량 미상"
                lines.append(f"- {item['name']}: {amount_display}")

        return "\n".join(lines)

    @staticmethod
    def _status_message(status: str) -> str:
        messages = {
            "INGREDIENT_MISSING": "원본 레시피 기준으로 빠진 재료가 있어 결과 해석에 주의가 필요합니다.",
            "GRAIN_SHORTAGE": "곡물량이 부족해 정상적인 비율 계산이 어렵습니다.",
            "WATER_EXCESS": "원본보다 물 비율이 많이 높습니다.",
            "WATER_SHORTAGE": "원본보다 물 비율이 낮습니다.",
            "NURUK_EXCESS": "원본보다 누룩 비율이 많이 높습니다.",
            "NURUK_SHORTAGE": "원본보다 누룩 비율이 낮습니다.",
            "PERFECT_BALANCE": "원본 레시피와 크게 벗어나지 않는 비율입니다.",
        }
        return messages.get(status, status)

    @staticmethod
    def _calculate_estimated_abv(grain_amount: float, water_amount: float) -> str:
        total_volume = grain_amount + water_amount
        if total_volume <= 0:
            return "측정 불가"
        abv = (grain_amount * 0.15 / total_volume) * 100
        return f"{abv:.1f}%"

    @staticmethod
    def _normalize_amount(amount_text: str, unit: str) -> float:
        amount = float(amount_text)
        if unit in ["kg"]:
            return amount * 1000
        if unit in ["l", "L", "리터"]:
            return amount * 1000
        return amount

    @staticmethod
    def _to_float(value: Any) -> float | None:
        try:
            if value is None:
                return None
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _safe_ratio(numerator: float, denominator: float) -> float:
        if denominator <= 0:
            return 0.0
        return numerator / denominator

    def _map_user_ingredient_name(self, raw_name: str, original_names: list[str]) -> str | None:
        normalized = raw_name.strip()
        for original_name in original_names:
            if normalized in original_name or original_name in normalized:
                return original_name
        return None

    def _is_water(self, name: str) -> bool:
        return bool(self.WATER_PATTERN.match(name))

    def _is_grain(self, name: str) -> bool:
        return bool(self.GRAIN_PATTERN.match(name))

    def _is_nuruk(self, name: str) -> bool:
        return bool(self.NURUK_PATTERN.match(name))


# --------------------
# LLM 답변
# --------------------


def generate_answer_v2(
    question: str,
    context: str,
    query_type: str,
    domain: str,
) -> LLMResult:
    query_guide = {
        QueryType.ATTRIBUTE_DETAIL: "도수, 양조장, 출처, 계절, 맛과 향 같은 속성 중심으로 답변합니다.",
        QueryType.PROCEDURE_DETAIL: "재료, 제조 순서, 발효와 숙성 정보 중심으로 답변합니다.",
        QueryType.COMPARE: "차이점과 공통점을 구분해서 답변합니다.",
        QueryType.RECOMMEND: "후보별 추천 이유와 확인된 제품 정보를 함께 답변합니다.",
        QueryType.UNKNOWN: "질문과 가장 관련 있는 정보만 사용해 답변합니다.",
    }.get(query_type, "질문과 가장 관련 있는 정보만 사용해 답변합니다.")

    if domain == SoolDomain.MODERN:
        system_prompt = "You are a helpful assistant specialized in modern Korean liquor products."
        domain_expert = "현대주 제품 정보와 비교, 추천 질문에 답변하는 전문가"
        structure_guide = """
- 현대주 상세 질문이면 `### 제품 정보`, `### 확인된 정보` 순서로 정리합니다.
- 현대주 추천 질문이면 후보마다 제품 정보, 추천 이유, 확인된 정보를 함께 적습니다.
- 현대주 비교 질문이면 `### 비교 대상`, `### 공통점`, `### 차이점` 순서로 정리합니다.
""".strip()
    else:
        system_prompt = "You are a helpful assistant specialized in traditional Korean liquor."
        domain_expert = "전통주 레시피와 비교, 설명 질문에 답변하는 전문가"
        structure_guide = "질문에 맞는 핵심 정보만 간결하게 정리합니다."

    prompt = f"""
당신은 {domain_expert}입니다.

규칙:
- 반드시 제공된 정보만 사용합니다.
- 정보에 없는 내용은 추측하지 말고 정보가 없다고 답변합니다.
- 같은 이름의 술이라도 출처가 다르면 구분해서 설명합니다.
- 가능하면 술 이름과 출처를 함께 표시합니다.
- 첫 문장에서 사용자 질문에 대한 직접 답을 먼저 말합니다.
- 마크다운 표를 사용하지 않습니다.
- 번호 목록을 사용하지 않습니다.
- 필요하면 `###` 소제목과 `-` 불릿만 사용합니다.
- 디버그 문구(예: confidence, 응답 방식, 검색 근거, 질문 분류)를 출력하지 않습니다.
- 현대주 질문이면 가능할 때 제품 정보, 성분, 도수, 특징, 비교 포인트 또는 추천 이유를 함께 정리합니다.
- 현재 질문 유형: {query_type}
- 답변 방향: {query_guide}
- 출력 구조 지침:
{structure_guide}

[정보]
{context}

[사용자 질문]
{question}
""".strip()

    try:
        response = client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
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


def refine_ratio_answer_v2(question: str, calculated_answer: str, domain: str) -> LLMResult:
    system_prompt = "You are a helpful assistant specialized in traditional Korean liquor brewing."
    prompt = f"""
Rewrite the calculated brewing-ratio result into a concise Korean user-facing answer.

Rules:
- Do not change any numeric value, ingredient name, recipe title, source, missing ingredient list, status, or ABV from the calculated result.
- Explain clearly that the user provided only water if the calculated result indicates missing grain or nuruk.
- If only water was provided, say that a meaningful grain/water/nuruk ratio cannot be calculated from the user input alone.
- Keep the answer practical and natural, without exposing internal labels such as answer_type, llm_called, metadata, or confidence.
- Use short sections and bullet points.
- Do not invent extra recipe data.

Domain: {domain}

[User question]
{question}

[Calculated result]
{calculated_answer}
""".strip()

    try:
        response = client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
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


def verify_question_v2(
    question: str,
    analysis: QuestionAnalysis,
    session_context: dict[str, Any],
) -> VerificationResult | None:
    allowed_query_types = [
        QueryType.SIMPLE_LOOKUP,
        QueryType.ATTRIBUTE_DETAIL,
        QueryType.PROCEDURE_DETAIL,
        QueryType.INGREDIENT_SEARCH,
        QueryType.COMPARE,
        QueryType.RECOMMEND,
        QueryType.RATIO_CALCULATION,
        QueryType.OUT_OF_DOMAIN,
        QueryType.UNKNOWN,
        QueryType.GREETING,
        QueryType.HELP,
    ]
    prompt = f"""
당신은 한국 술 챗봇의 질문 분류 검증기입니다.
반드시 JSON만 출력하세요.

허용 query_type:
{", ".join(allowed_query_types)}

규칙:
- 답변을 생성하지 말고 분류만 하세요.
- 술 도메인 질문이 아니면 is_domain_related=false 와 query_type=OUT_OF_DOMAIN 으로 반환하세요.
- 질문이 술 도메인이지만 의도를 확정하기 어렵다면 query_type=UNKNOWN 으로 반환하세요.
- 현재 분석 결과가 틀렸다고 판단되면 더 적절한 query_type으로 교정하세요.
- needs_clarification=true 인 경우 clarification_message를 반드시 채우세요.

현재 분석 결과:
{{
  "domain": "{analysis.domain}",
  "query_type": "{analysis.query_type}",
  "scope": "{analysis.scope}",
  "confidence": {analysis.confidence:.2f}
}}

세션 문맥:
{json.dumps(session_context, ensure_ascii=False)}

질문:
{question}

출력 형식:
{{
  "is_domain_related": true,
  "query_type": "RECOMMEND",
  "domain_hint": "traditional|modern|null",
  "needs_retrieval": true,
  "needs_clarification": false,
  "clarification_message": null
}}
""".strip()

    try:
        response = client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "You validate user intent for a Korean liquor chatbot and return JSON only."},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )
        payload = json.loads(response.choices[0].message.content or "{}")
    except (OpenAIError, json.JSONDecodeError, TypeError, ValueError):
        return None

    query_type = str(payload.get("query_type") or QueryType.UNKNOWN)
    if query_type not in allowed_query_types:
        query_type = QueryType.UNKNOWN

    domain_hint = payload.get("domain_hint")
    if domain_hint not in [SoolDomain.TRADITIONAL, SoolDomain.MODERN, None, "null", "None"]:
        domain_hint = None
    if domain_hint in ["null", "None"]:
        domain_hint = None

    return VerificationResult(
        is_domain_related=bool(payload.get("is_domain_related", False)),
        query_type=query_type,
        domain_hint=domain_hint,
        needs_retrieval=bool(payload.get("needs_retrieval", True)),
        needs_clarification=bool(payload.get("needs_clarification", False)),
        clarification_message=payload.get("clarification_message"),
    )


# --------------------
# 답변 플래너
# --------------------


def build_answer_plan(analysis: QuestionAnalysis, docs: list) -> AnswerPlan:
    query_type = analysis.query_type
    if query_type == QueryType.RATIO_CALCULATION:
        return AnswerPlan(query_type=query_type, requires_llm=False, answer_strategy="ratio", context_limit=0)
    if query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
        return AnswerPlan(query_type=query_type, requires_llm=False, answer_strategy="template", context_limit=4)
    if query_type == QueryType.SIMPLE_LOOKUP:
        return AnswerPlan(query_type=query_type, requires_llm=False, answer_strategy="detail_template", context_limit=3)
    if query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL, QueryType.COMPARE]:
        requires_llm = bool(docs)
        return AnswerPlan(query_type=query_type, requires_llm=requires_llm, answer_strategy="llm", context_limit=4)
    if query_type in [QueryType.OUT_OF_DOMAIN, QueryType.GREETING, QueryType.HELP]:
        return AnswerPlan(query_type=query_type, requires_llm=False, answer_strategy="fixed", context_limit=0)
    return AnswerPlan(query_type=query_type, requires_llm=False, answer_strategy="template", context_limit=3)


class AnsweringService:
    """질문 유형에 따라 템플릿, LLM, 비율 계산 경로를 선택함."""

    def __init__(self, formatter: ResponseFormatterV2 | None = None):
        self.formatter = formatter or ResponseFormatterV2()
        self.template_service = TemplateAnswerServiceV2(self.formatter)
        self.ratio_service = RatioCalculationService()

    def answer(
        self,
        question: str,
        analysis: QuestionAnalysis,
        docs: list,
        recipe: dict | None = None,
        run_llm: bool = True,
    ) -> AnswerResult:
        if analysis.query_type == QueryType.GREETING:
            return AnswerResult(answer=self.formatter.greeting(domain=analysis.domain), answer_type="greeting", llm_called=False, timings={})
        if analysis.query_type == QueryType.HELP:
            return AnswerResult(answer=self.formatter.help(domain=analysis.domain), answer_type="help", llm_called=False, timings={})
        if analysis.query_type == QueryType.OUT_OF_DOMAIN:
            return AnswerResult(answer=self.formatter.out_of_domain(domain=analysis.domain), answer_type="out_of_domain", llm_called=False, timings={})
        if analysis.query_type == QueryType.UNKNOWN:
            return AnswerResult(answer=self.formatter.unknown(domain=analysis.domain), answer_type="unknown", llm_called=False, timings={})

        if analysis.query_type == QueryType.RATIO_CALCULATION:
            calculated_result = self.ratio_service.calculate(question, recipe or {})
            if not run_llm or calculated_result.answer_type == "ratio_unavailable":
                return calculated_result

            llm_started_at = time.perf_counter()
            llm_result = refine_ratio_answer_v2(
                question=question,
                calculated_answer=calculated_result.answer,
                domain=analysis.domain,
            )
            llm_ms = round((time.perf_counter() - llm_started_at) * 1000, 2)
            timings = dict(calculated_result.timings)
            timings["llm_ms"] = llm_ms
            return AnswerResult(
                answer=self.formatter.sanitize_user_answer(llm_result.answer),
                answer_type="ratio_llm",
                llm_called=True,
                token_usage=llm_result.token_usage,
                evidence=calculated_result.evidence,
                context=calculated_result.answer,
                timings=timings,
            )

        plan = build_answer_plan(analysis, docs)
        if not run_llm or not plan.requires_llm:
            return self.template_service.answer(question, analysis, docs)

        context = self._build_context(docs, plan.context_limit)
        llm_started_at = time.perf_counter()
        llm_result = generate_answer_v2(
            question=question,
            context=context,
            query_type=analysis.query_type,
            domain=analysis.domain,
        )
        llm_ms = round((time.perf_counter() - llm_started_at) * 1000, 2)
        return AnswerResult(
            answer=self.formatter.sanitize_user_answer(llm_result.answer),
            answer_type="llm",
            llm_called=True,
            token_usage=llm_result.token_usage,
            evidence=self.formatter.evidence(docs),
            context=context,
            timings={"llm_ms": llm_ms},
        )

    @staticmethod
    def _build_context(docs: list, context_limit: int) -> str:
        context_blocks = []
        total_len = 0
        max_total_chars = 2800
        max_chars_per_doc = 850
        for index, doc in enumerate(docs[:context_limit], 1):
            title = doc.metadata.get("title", "제목 없음")
            source = doc.metadata.get("source", "출처 미상")
            dataset_type = doc.metadata.get("dataset_type")
            content = doc.page_content.strip()[:max_chars_per_doc]
            if dataset_type == "modern":
                extra_lines = []
                for key in ("alcohol", "ingredients", "brewery", "style", "pairing", "special_note"):
                    value = doc.metadata.get(key)
                    if value:
                        extra_lines.append(f"{key}: {value}")
                block = f"[참고 정보 {index}] {title} ({source})\n{content}"
                if extra_lines:
                    block = f"{block}\n" + "\n".join(extra_lines)
            else:
                block = f"[참고 정보 {index}] {title} ({source})\n{content}"
            if total_len + len(block) > max_total_chars:
                break
            context_blocks.append(block)
            total_len += len(block)
        return "\n\n---\n\n".join(context_blocks)


def _token_usage(response) -> TokenUsage | None:
    if not response.usage:
        return None
    return TokenUsage(
        prompt_tokens=response.usage.prompt_tokens,
        completion_tokens=response.usage.completion_tokens,
        total_tokens=response.usage.total_tokens,
    )

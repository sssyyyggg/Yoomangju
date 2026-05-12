"""Dataset domain routing rules."""

from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import SoolDomain


MODERN_KEYWORD = "현대"


def has_explicit_modern_keyword(query: str) -> bool:
    """현대주 관련 명시적 키워드가 포함되어 있는지 확인함."""
    modern_keywords = ["현대", "요즘", "시판", "마트"]
    return any(k in (query or "") for k in modern_keywords)


def has_explicit_traditional_keyword(query: str) -> bool:
    """전통주 관련 명시적 키워드가 포함되어 있는지 확인함."""
    traditional_keywords = ["전통주", "고대", "옛날", "문헌", "고문헌"]
    return any(k in (query or "") for k in traditional_keywords)


def resolve_domain(question: str, session: SoolChatSession | None = None) -> str:
    """질문의 명시적 도메인 신호만으로 기본 도메인 결정함."""
    if has_explicit_modern_keyword(question):
        return SoolDomain.MODERN
    return SoolDomain.TRADITIONAL


def strip_domain_keyword(question: str, domain: str) -> str:
    """Remove routing-only keywords from the retrieval query."""
    if domain != SoolDomain.MODERN:
        return question
    cleaned = (question or "").replace(MODERN_KEYWORD, " ").strip()
    return " ".join(cleaned.split()) or question

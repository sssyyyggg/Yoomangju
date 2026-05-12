"""Dataset domain routing rules."""

from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import SoolDomain


MODERN_KEYWORDS = ("현대주", "현대")
TRADITIONAL_KEYWORDS = ("전통주",)


def has_explicit_modern_keyword(question: str) -> bool:
    """질문에 현대주 도메인 명시 키워드가 있는지 확인함."""
    text = question or ""
    return any(keyword in text for keyword in MODERN_KEYWORDS)


def has_explicit_traditional_keyword(question: str) -> bool:
    """질문에 전통주 도메인 명시 키워드가 있는지 확인함."""
    text = question or ""
    return any(keyword in text for keyword in TRADITIONAL_KEYWORDS)


def resolve_domain(question: str, session: SoolChatSession | None = None) -> str:
    """질문의 명시적 도메인 신호만으로 기본 도메인 결정함."""
    if has_explicit_modern_keyword(question):
        return SoolDomain.MODERN
    if has_explicit_traditional_keyword(question):
        return SoolDomain.TRADITIONAL
    return SoolDomain.TRADITIONAL


def strip_domain_keyword(question: str, domain: str) -> str:
    """Remove routing-only keywords from the retrieval query."""
    cleaned = question or ""
    keywords = MODERN_KEYWORDS if domain == SoolDomain.MODERN else TRADITIONAL_KEYWORDS
    for keyword in keywords:
        cleaned = cleaned.replace(keyword, " ")
    cleaned = cleaned.strip()
    return " ".join(cleaned.split()) or question

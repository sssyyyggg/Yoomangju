"""Dataset domain routing rules."""

from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import SoolDomain


MODERN_KEYWORD = "현대"


def has_explicit_modern_keyword(question: str) -> bool:
    """질문에 현대주 도메인 명시 키워드가 있는지 확인함."""
    return MODERN_KEYWORD in (question or "")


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

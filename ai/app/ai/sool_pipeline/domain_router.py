"""Dataset domain routing rules."""

from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import SoolDomain


MODERN_KEYWORD = "\ud604\ub300"


def resolve_domain(question: str, session: SoolChatSession | None = None) -> str:
    """Route to the modern dataset when the user explicitly says 'modern'."""
    if MODERN_KEYWORD in (question or ""):
        return SoolDomain.MODERN
    if session and session.current_domain:
        return session.current_domain
    return SoolDomain.TRADITIONAL

"""AI 파이프라인 내부 공통 타입."""

from dataclasses import dataclass, field
from typing import Any


class SoolIntent:
    SIMPLE_LOOKUP = "SIMPLE_LOOKUP"
    RECIPE_DETAIL = "RECIPE_DETAIL"
    INGREDIENT_SEARCH = "INGREDIENT_SEARCH"
    COMPARE = "COMPARE"
    RECOMMEND = "RECOMMEND"
    OUT_OF_DOMAIN = "OUT_OF_DOMAIN"
    UNKNOWN = "UNKNOWN"
    GREETING = "GREETING"
    HELP = "HELP"


class ContextType:
    NONE = "NONE"
    RECIPE = "RECIPE"
    RESULT_LIST = "RESULT_LIST"
    SELECTION = "SELECTION"


class SoolDomain:
    TRADITIONAL = "traditional"
    MODERN = "modern"
    UNKNOWN = "unknown"


@dataclass
class RouteResult:
    intent: str
    confidence: float
    target_title: str | None = None
    target_source: str | None = None
    found_titles: list[str] = field(default_factory=list)
    found_sources: list[str] = field(default_factory=list)
    router_type: str = "RULE"  # "RULE" or "SEMANTIC"


@dataclass
class ContextResolution:
    is_contextual: bool = False
    context_type: str = ContextType.NONE
    route_question: str | None = None
    search_question: str | None = None
    target_recipe_id: str | None = None
    target_title: str | None = None
    target_source: str | None = None
    explicit_titles: list[str] = field(default_factory=list)
    explicit_sources: list[str] = field(default_factory=list)
    last_results: list[dict[str, Any]] = field(default_factory=list)
    is_expansion: bool = False  # '다른', '더' 등 기존 결과를 제외하고 새로 찾아야 하는 경우


@dataclass
class TokenUsage:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


@dataclass
class LLMResult:
    answer: str
    token_usage: TokenUsage | None = None


@dataclass
class AnswerResult:
    answer: str
    answer_type: str
    llm_called: bool
    token_usage: TokenUsage | None = None
    evidence: str | None = None
    context: str | None = None


@dataclass
class PipelineResult:
    question: str
    answer: str
    route: RouteResult
    llm_generated: bool
    answer_type: str
    token_usage: TokenUsage | None = None
    timings: dict[str, float] = field(default_factory=dict)
    retrieval: dict[str, Any] | None = None

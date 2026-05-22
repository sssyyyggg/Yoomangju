"""
v2 파이프라인의 핵심 모델과 호환 헬퍼.

담당 역할:
- 분석, 검색, 답변, 세션 경계에서 쓰는 데이터 구조 정의
- API 호환을 위한 기존 intent/domain 상수 유지
- v2 query type과 기존 intent 간 변환 헬퍼 제공

하지 않는 일:
- 런타임 질문 해석
- 검색 실행
- 답변 생성
"""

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


class QueryType:
    SIMPLE_LOOKUP = "SIMPLE_LOOKUP"
    ATTRIBUTE_DETAIL = "ATTRIBUTE_DETAIL"
    PROCEDURE_DETAIL = "PROCEDURE_DETAIL"
    INGREDIENT_SEARCH = "INGREDIENT_SEARCH"
    COMPARE = "COMPARE"
    RECOMMEND = "RECOMMEND"
    RATIO_CALCULATION = "RATIO_CALCULATION"
    OUT_OF_DOMAIN = "OUT_OF_DOMAIN"
    UNKNOWN = "UNKNOWN"
    GREETING = "GREETING"
    HELP = "HELP"


class ContextType:
    NONE = "NONE"
    RECIPE = "RECIPE"
    RESULT_LIST = "RESULT_LIST"
    SELECTION = "SELECTION"


class ScopeType:
    NONE = "NONE"
    SELECTION = "SELECTION"
    CURRENT_RECIPE = "CURRENT_RECIPE"
    LAST_RESULTS = "LAST_RESULTS"
    COMPARE_CONTEXT = "COMPARE_CONTEXT"
    EXPLICIT_RECIPE = "EXPLICIT_RECIPE"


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
class VerificationResult:
    is_domain_related: bool
    query_type: str
    domain_hint: str | None = None
    needs_retrieval: bool = True
    needs_clarification: bool = False
    clarification_message: str | None = None


@dataclass
class AnswerResult:
    answer: str
    answer_type: str
    llm_called: bool
    token_usage: TokenUsage | None = None
    evidence: str | None = None
    context: str | None = None
    timings: dict[str, float] = field(default_factory=dict)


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
    debug: dict[str, Any] | None = None


@dataclass
class ScopeResolution:
    scope_type: str = ScopeType.NONE
    is_contextual: bool = False
    route_question: str | None = None
    search_question: str | None = None
    target_recipe_id: str | None = None
    target_title: str | None = None
    target_source: str | None = None
    explicit_titles: list[str] = field(default_factory=list)
    explicit_sources: list[str] = field(default_factory=list)
    last_results: list[dict[str, Any]] = field(default_factory=list)
    compare_recipes: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class EntityMatch:
    recipe_ids: list[str] = field(default_factory=list)
    titles: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)


@dataclass
class QueryConstraints:
    include_ingredients: list[str] = field(default_factory=list)
    exclude_ingredients: list[str] = field(default_factory=list)
    include_ingredient_categories: list[str] = field(default_factory=list)
    attribute_keys: list[str] = field(default_factory=list)
    compare_targets: list[str] = field(default_factory=list)
    meta_features: list[str] = field(default_factory=list)


@dataclass
class QuestionAnalysis:
    domain: str = SoolDomain.UNKNOWN
    scope: str = ScopeType.NONE
    query_type: str = QueryType.UNKNOWN
    entities: EntityMatch = field(default_factory=EntityMatch)
    constraints: QueryConstraints = field(default_factory=QueryConstraints)
    normalized_query: str | None = None
    search_query: str | None = None
    original_search_query: str | None = None
    domain_anchor_added: bool = False
    confidence: float = 0.0
    requires_llm: bool = False


@dataclass
class RetrievalPlan:
    domain: str
    query_type: str
    search_query: str
    target_recipe_ids: list[str] = field(default_factory=list)
    include_ingredients: list[str] = field(default_factory=list)
    exclude_ingredients: list[str] = field(default_factory=list)
    include_ingredient_categories: list[str] = field(default_factory=list)
    compare_target_ids: list[str] = field(default_factory=list)
    attribute_keys: list[str] = field(default_factory=list)
    avoid_terms: list[str] = field(default_factory=list)
    candidate_strategy: str = "broad"
    rerank_strategy: str = "default"


@dataclass
class AnswerPlan:
    query_type: str
    requires_llm: bool = False
    answer_strategy: str = "template"
    context_limit: int = 3


def legacy_intent_from_query_type(query_type: str) -> str:
    if query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL, QueryType.RATIO_CALCULATION]:
        return SoolIntent.RECIPE_DETAIL
    if query_type == QueryType.INGREDIENT_SEARCH:
        return SoolIntent.INGREDIENT_SEARCH
    if query_type == QueryType.COMPARE:
        return SoolIntent.COMPARE
    if query_type == QueryType.RECOMMEND:
        return SoolIntent.RECOMMEND
    if query_type == QueryType.OUT_OF_DOMAIN:
        return SoolIntent.OUT_OF_DOMAIN
    if query_type == QueryType.GREETING:
        return SoolIntent.GREETING
    if query_type == QueryType.HELP:
        return SoolIntent.HELP
    if query_type == QueryType.SIMPLE_LOOKUP:
        return SoolIntent.SIMPLE_LOOKUP
    return SoolIntent.UNKNOWN

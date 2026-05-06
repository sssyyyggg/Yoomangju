"""Swagger 노출용 AI 디버그 API 스키마."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DebugRouteState(BaseModel):
    intent: str
    confidence: float
    target_title: str | None = None
    target_source: str | None = None
    found_titles: list[str] = Field(default_factory=list)
    found_sources: list[str] = Field(default_factory=list)
    elapsed_ms: float | None = None


class DebugRetrievalDoc(BaseModel):
    title: str | None = None
    source: str | None = None
    section: str | None = None
    chunk_type: str | None = None
    recipe_id: str | None = None
    rerank_score: float | None = None
    content_preview: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DebugRetrievalState(BaseModel):
    refined_query: str
    is_followup: bool = False
    context_type: str | None = None
    reference_recipe_ids: list[str] = Field(default_factory=list)
    target_recipe_id: str | None = None
    docs: list[DebugRetrievalDoc] = Field(default_factory=list)
    elapsed_ms: float | None = None


class DebugTokenUsage(BaseModel):
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class DebugAnswerState(BaseModel):
    answer: str
    answer_type: str
    llm_called: bool
    token_usage: DebugTokenUsage | None = None
    evidence: str | None = None
    elapsed_ms: float | None = None


class DebugPipelineState(BaseModel):
    session_id: str | None = "debug-session"
    question: str | None = None
    route: DebugRouteState | None = None
    semantic_route: DebugRouteState | None = None
    retrieval: DebugRetrievalState | None = None
    answer: DebugAnswerState | None = None
    timings: dict[str, float] = Field(default_factory=dict)


class DebugStageRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str | None = "debug-session"
    question: str | None = None
    state: DebugPipelineState | None = None
    run_llm: bool = True


class DebugStageResponse(BaseModel):
    ok: bool
    stage: str
    state: DebugPipelineState
    error: str | None = None


class DebugQuestionItem(BaseModel):
    id: str | None = None
    question: str
    expected_intent: str | None = None


class DebugBatchRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    questions: list[DebugQuestionItem] | None = None
    dataset_path: str | None = None
    run_llm: bool = False


class DebugBatchItemResult(BaseModel):
    id: str | None = None
    question: str
    expected_intent: str | None = None
    predicted_intent: str | None = None
    correct: bool | None = None
    llm_called: bool = False
    token_usage: DebugTokenUsage | None = None
    timings: dict[str, float] = Field(default_factory=dict)
    answer_type: str | None = None
    error: str | None = None


class DebugBatchResponse(BaseModel):
    ok: bool
    total: int
    evaluated: int
    correct: int | None = None
    accuracy: float | None = None
    results: list[DebugBatchItemResult]
    error: str | None = None


class DebugFullPipelineRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    user_id: int | None = None
    session_id: str = "debug-session"
    question: str
    run_llm: bool = True
    save_session: bool = True


class DebugTimingItem(BaseModel):
    stage: str
    ms: float


class DebugFullPipelineDebug(BaseModel):
    context_type: str | None = None
    followup_reason: str | None = None
    route_question: str | None = None
    search_question: str | None = None
    target_recipe_id: str | None = None
    semantic_router_used: bool = False
    qa_cache_hit: bool = False
    qa_cache_similarity: float | None = None
    session_snapshot_before: dict[str, Any] = Field(default_factory=dict)
    session_snapshot_after: dict[str, Any] = Field(default_factory=dict)


class DebugFullPipelineResponse(BaseModel):
    ok: bool
    session_id: str
    question: str
    answer: str | None = None
    intent: str | None = None
    is_followup: bool = False
    followup_reason: str | None = None
    llm_generated: bool = False
    rag_called: bool = False
    answer_type: str | None = None
    reference_recipe_ids: list[str] = Field(default_factory=list)
    cached_recipe_id_before: str | None = None
    cached_recipe_id_after: str | None = None
    route: DebugRouteState | None = None
    retrieval: DebugRetrievalState | None = None
    timings: list[DebugTimingItem] = Field(default_factory=list)
    debug: DebugFullPipelineDebug | None = None
    error: str | None = None

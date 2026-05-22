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
    router_type: str | None = None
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
    domain: str | None = None
    rag_used: bool = False
    selected_index: str | None = None
    context_type: str | None = None
    followup_reason: str | None = None
    route_question: str | None = None
    search_question: str | None = None
    reference_recipe_ids: list[str] = Field(default_factory=list)
    target_recipe_id: str | None = None
    verifier_called: bool = False
    verified_query_type: str | None = None
    docs: list[DebugRetrievalDoc] = Field(default_factory=list)
    elapsed_ms: float | None = None


class DebugTokenUsage(BaseModel):
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class DebugQuestionItem(BaseModel):
    id: str | None = None
    session_id: str | None = None
    reset_session: bool = False
    question: str
    expected_intent: str | None = None


class DebugBatchRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    questions: list[DebugQuestionItem] | None = None
    dataset_path: str | None = None
    run_llm: bool = False


class DebugBatchItemResult(BaseModel):
    id: str | None = None
    session_id: str | None = None
    question: str
    expected_intent: str | None = None
    predicted_intent: str | None = None
    correct: bool | None = None
    is_followup: bool = False
    context_type: str | None = None
    followup_reason: str | None = None
    rag_called: bool = False
    cached_recipe_id_before: str | None = None
    cached_recipe_id_after: str | None = None
    reference_recipe_ids: list[str] = Field(default_factory=list)
    llm_called: bool = False
    token_usage: DebugTokenUsage | None = None
    timings: dict[str, float] = Field(default_factory=dict)
    answer_type: str | None = None
    verifier_called: bool = False
    verified_query_type: str | None = None
    error: str | None = None


class DebugBatchResponse(BaseModel):
    ok: bool
    total: int
    evaluated: int
    correct: int | None = None
    accuracy: float | None = None
    results: list[DebugBatchItemResult]
    error: str | None = None


class DebugDetailQuestionItem(BaseModel):
    id: str | None = None
    question: str
    expected_intent: str | None = None
    is_modern: bool = False


class DebugDetailBatchRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    dataset_path: str
    run_llm: bool = False


class DebugDetailBatchItemResult(BaseModel):
    id: str | None = None
    question: str
    answer: str | None = None
    is_modern: bool = False
    expected_intent: str | None = None
    predicted_intent: str | None = None
    correct: bool | None = None
    is_followup: bool = False
    rag_called: bool = False
    verifier_called: bool = False
    verified_query_type: str | None = None
    llm_called: bool = False
    reference_recipe_ids: list[str] = Field(default_factory=list)
    total_time: float | None = None
    error: str | None = None


class DebugDetailBatchResponse(BaseModel):
    ok: bool
    total: int
    evaluated: int
    correct: int | None = None
    unknown: int = 0
    accuracy: float | None = None
    results: list[DebugDetailBatchItemResult]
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
    verifier_called: bool = False
    verified_query_type: str | None = None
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


class DebugChatLogItem(BaseModel):
    session_id: str
    user_id: int | None = None
    question: str | None = None
    answer: str | None = None
    ai_logs: dict[str, Any] = Field(default_factory=dict)
    total_sec: float | None = None
    llm_called: bool = False
    intent_type: str | None = None
    is_followup: bool = False
    created_at: str | None = None


class DebugChatLogListResponse(BaseModel):
    ok: bool
    count: int
    skip: int
    limit: int
    data: list[DebugChatLogItem] = Field(default_factory=list)
    error: str | None = None

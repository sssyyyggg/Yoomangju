"""AI 파이프라인 단계별 디버그 엔드포인트."""

import json
import time
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter

from app.ai.sool_pipeline.engine import get_engine_async
from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.template_answer import TemplateAnswerService
from app.ai.sool_pipeline.types import RouteResult, SoolIntent
from app.core.config import AI_DIR, resolve_ai_path
from app.schemas.ai_debug import (
    DebugAnswerState,
    DebugBatchItemResult,
    DebugBatchRequest,
    DebugBatchResponse,
    DebugQuestionItem,
    DebugPipelineState,
    DebugRetrievalDoc,
    DebugRetrievalState,
    DebugRouteState,
    DebugStageRequest,
    DebugStageResponse,
    DebugTokenUsage,
)


router = APIRouter()


@router.post("/rule-route", response_model=DebugStageResponse)
async def rule_route(request: DebugStageRequest):
    state = _state_from_request(request)
    question = _question_from_state(state)
    try:
        engine = await get_engine_async()
        start = time.perf_counter()
        route = engine.rule_route(question)
        elapsed_ms = _elapsed_ms(start)
        state.route = _route_state(route, elapsed_ms)
        state.timings["rule_route_ms"] = elapsed_ms
        return DebugStageResponse(ok=True, stage="rule-route", state=state)
    except Exception as exc:
        return DebugStageResponse(ok=False, stage="rule-route", state=state, error=str(exc))


@router.post("/semantic-route", response_model=DebugStageResponse)
async def semantic_route(request: DebugStageRequest):
    state = _state_from_request(request)
    question = _question_from_state(state)
    try:
        engine = await get_engine_async()
        start = time.perf_counter()
        route = engine.semantic_route(question)
        elapsed_ms = _elapsed_ms(start)
        state.semantic_route = _route_state(route, elapsed_ms)
        state.timings["semantic_route_ms"] = elapsed_ms
        return DebugStageResponse(ok=True, stage="semantic-route", state=state)
    except Exception as exc:
        return DebugStageResponse(ok=False, stage="semantic-route", state=state, error=str(exc))


@router.post("/retrieve", response_model=DebugStageResponse)
async def retrieve(request: DebugStageRequest):
    state = _state_from_request(request)
    question = _question_from_state(state)
    try:
        engine = await get_engine_async()
        route = _effective_route(state)
        start = time.perf_counter()
        refined_query, docs = engine.retrieve(question, route)
        elapsed_ms = _elapsed_ms(start)
        state.retrieval = DebugRetrievalState(
            refined_query=refined_query,
            docs=[DebugRetrievalDoc(**doc) for doc in engine.rag_engine.docs_to_payload(docs)],
            elapsed_ms=elapsed_ms,
        )
        state.timings["retrieve_ms"] = elapsed_ms
        return DebugStageResponse(ok=True, stage="retrieve", state=state)
    except Exception as exc:
        return DebugStageResponse(ok=False, stage="retrieve", state=state, error=str(exc))


@router.post("/template-answer", response_model=DebugStageResponse)
async def template_answer(request: DebugStageRequest):
    state = _state_from_request(request)
    question = _question_from_state(state)
    try:
        route = _effective_route(state)
        retrieval = state.retrieval
        if retrieval is None:
            engine = await get_engine_async()
            refined_query, docs = engine.retrieve(question, route)
            retrieval = DebugRetrievalState(
                refined_query=refined_query,
                docs=[DebugRetrievalDoc(**doc) for doc in engine.rag_engine.docs_to_payload(docs)],
            )
            state.retrieval = retrieval

        docs = [_doc_from_payload(doc) for doc in retrieval.docs]
        template_service = TemplateAnswerService()
        start = time.perf_counter()
        answer = template_service.try_template_answer(retrieval.refined_query, docs, route.intent)
        if answer is None:
            answer = template_service.fallback_answer(docs, route.intent)
        elapsed_ms = _elapsed_ms(start)
        state.answer = DebugAnswerState(
            answer=answer.answer,
            answer_type=answer.answer_type,
            llm_called=answer.llm_called,
            token_usage=_token_usage_state(answer.token_usage),
            evidence=answer.evidence,
            elapsed_ms=elapsed_ms,
        )
        state.timings["answer_ms"] = elapsed_ms
        return DebugStageResponse(ok=True, stage="template-answer", state=state)
    except Exception as exc:
        return DebugStageResponse(ok=False, stage="template-answer", state=state, error=str(exc))


@router.post("/pipeline", response_model=DebugStageResponse)
async def pipeline(request: DebugStageRequest):
    state = _state_from_request(request)
    question = _question_from_state(state)
    try:
        engine = await get_engine_async()
        result = engine.handle_request(SoolChatSession(), question, run_llm=request.run_llm)
        state.route = _route_state(result.route, result.timings.get("route_ms"))
        if result.retrieval:
            state.retrieval = DebugRetrievalState(
                refined_query=result.retrieval.get("refined_query", question),
                is_followup=result.retrieval.get("is_followup", False),
                context_type=result.retrieval.get("context_type"),
                reference_titles=result.retrieval.get("reference_titles", []),
                reference_sources=result.retrieval.get("reference_sources", []),
                target_recipe_id=result.retrieval.get("target_recipe_id"),
                docs=[DebugRetrievalDoc(**doc) for doc in result.retrieval.get("docs", [])],
                elapsed_ms=result.timings.get("retrieve_ms"),
            )
        state.answer = DebugAnswerState(
            answer=result.answer,
            answer_type=result.answer_type,
            llm_called=result.llm_generated,
            token_usage=_token_usage_state(result.token_usage),
            elapsed_ms=result.timings.get("answer_ms"),
        )
        state.timings.update(result.timings)
        return DebugStageResponse(ok=True, stage="pipeline", state=state)
    except Exception as exc:
        return DebugStageResponse(ok=False, stage="pipeline", state=state, error=str(exc))


@router.post("/batch", response_model=DebugBatchResponse)
async def batch(request: DebugBatchRequest):
    try:
        questions = _load_questions(request)
        engine = await get_engine_async()
        results = []
        correct_count = 0
        evaluated = 0

        for item in questions:
            try:
                result = engine.handle_request(SoolChatSession(), item.question, run_llm=request.run_llm)
                predicted = result.route.intent
                correct = None
                if item.expected_intent:
                    evaluated += 1
                    correct = item.expected_intent == predicted
                    if correct:
                        correct_count += 1
                results.append(
                    DebugBatchItemResult(
                        id=item.id,
                        question=item.question,
                        expected_intent=item.expected_intent,
                        predicted_intent=predicted,
                        correct=correct,
                        llm_called=result.llm_generated,
                        token_usage=_token_usage_state(result.token_usage),
                        timings=result.timings,
                        answer_type=result.answer_type,
                    )
                )
            except Exception as exc:
                results.append(
                    DebugBatchItemResult(
                        id=item.id,
                        question=item.question,
                        expected_intent=item.expected_intent,
                        error=str(exc),
                    )
                )

        accuracy = round(correct_count / evaluated, 4) if evaluated else None
        return DebugBatchResponse(
            ok=True,
            total=len(questions),
            evaluated=evaluated,
            correct=correct_count if evaluated else None,
            accuracy=accuracy,
            results=results,
        )
    except Exception as exc:
        return DebugBatchResponse(ok=False, total=0, evaluated=0, results=[], error=str(exc))


def _state_from_request(request: DebugStageRequest) -> DebugPipelineState:
    if request.state:
        state = request.state
    else:
        state = DebugPipelineState()
    if request.question:
        state.question = request.question
    if request.session_id:
        state.session_id = request.session_id
    return state


def _question_from_state(state: DebugPipelineState) -> str:
    if not state.question:
        raise ValueError("question is required either at top level or in state.question")
    return state.question


def _effective_route(state: DebugPipelineState) -> RouteResult:
    base = state.route
    semantic = state.semantic_route
    chosen = semantic if semantic and semantic.intent != SoolIntent.UNKNOWN else base
    if chosen is None:
        raise ValueError("route state is required. Call /rule-route or /semantic-route first.")
    return RouteResult(
        intent=chosen.intent,
        confidence=chosen.confidence,
        target_title=chosen.target_title or (base.target_title if base else None),
        target_source=chosen.target_source or (base.target_source if base else None),
        found_titles=chosen.found_titles or (base.found_titles if base else []),
        found_sources=chosen.found_sources or (base.found_sources if base else []),
    )


def _route_state(route: RouteResult, elapsed_ms: float | None = None) -> DebugRouteState:
    return DebugRouteState(
        intent=route.intent,
        confidence=route.confidence,
        target_title=route.target_title,
        target_source=route.target_source,
        found_titles=route.found_titles,
        found_sources=route.found_sources,
        elapsed_ms=elapsed_ms,
    )


def _token_usage_state(token_usage) -> DebugTokenUsage | None:
    if token_usage is None:
        return None
    if isinstance(token_usage, dict):
        return DebugTokenUsage(**token_usage)
    return DebugTokenUsage(**asdict(token_usage))


class _PayloadDoc:
    def __init__(self, payload: DebugRetrievalDoc):
        self.metadata = payload.metadata or {}
        for key in ["title", "source", "section", "chunk_type", "recipe_id", "rerank_score"]:
            value = getattr(payload, key)
            if value is not None:
                self.metadata[key] = value
        self.page_content = payload.content_preview or ""


def _doc_from_payload(payload: DebugRetrievalDoc):
    return _PayloadDoc(payload)


def _load_questions(request: DebugBatchRequest):
    if request.questions:
        return request.questions
    if not request.dataset_path:
        raise ValueError("questions or dataset_path is required")

    path = resolve_ai_path(request.dataset_path)
    if not _is_relative_to(path.resolve(), AI_DIR.resolve()):
        raise ValueError("dataset_path must stay inside the ai directory")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [DebugQuestionItem(**item) for item in data]


def _is_relative_to(path: Path, base: Path):
    try:
        path.relative_to(base)
        return True
    except ValueError:
        return False


def _elapsed_ms(start: float):
    return round((time.perf_counter() - start) * 1000, 2)

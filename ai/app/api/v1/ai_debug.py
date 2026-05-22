"""AI 파이프라인 단계별 디버그 엔드포인트."""

import json
import logging
import time
from dataclasses import asdict
from pathlib import Path

from bson import ObjectId
from fastapi import APIRouter, Query

from app.ai.sool_pipeline.engine import get_engine_async
from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import RouteResult, SoolIntent
from app.core.config import AI_DIR, resolve_ai_path
from app.core.redis import redis_cache
from app.schemas.ai_debug import (
    DebugBatchItemResult,
    DebugBatchRequest,
    DebugBatchResponse,
    DebugChatLogItem,
    DebugChatLogListResponse,
    DebugDetailBatchItemResult,
    DebugDetailBatchRequest,
    DebugDetailBatchResponse,
    DebugDetailQuestionItem,
    DebugFullPipelineDebug,
    DebugFullPipelineRequest,
    DebugFullPipelineResponse,
    DebugQuestionItem,
    DebugRetrievalDoc,
    DebugRetrievalState,
    DebugRouteState,
    DebugTimingItem,
    DebugTokenUsage,
)
from app.core.database import db_client
from app.services.chat_persistence import persist_chat_turn
from app.services.session_lock import session_lock


router = APIRouter()
SESSION_TTL_SECONDS = 60 * 60 * 24
log = logging.getLogger("uvicorn.error")


@router.post(
    "/full-pipeline",
    response_model=DebugFullPipelineResponse,
    summary="Chatbot 디버깅용 전체 파이프라인 실행",
    description="세션 로드, 컨텍스트 판별, 라우팅, RAG, 답변 생성, 저장까지 한 번에 확인합니다.",
)
async def full_pipeline(request: DebugFullPipelineRequest):
    total_start = time.perf_counter()
    timings: list[DebugTimingItem] = []
    try:
        if request.save_session:
            async with session_lock(request.session_id):
                return await _run_full_pipeline(request, total_start, timings)
        return await _run_full_pipeline(request, total_start, timings)
    except Exception as exc:
        timings.append(DebugTimingItem(stage="total", ms=_elapsed_ms(total_start)))
        return DebugFullPipelineResponse(
            ok=False,
            session_id=request.session_id,
            question=request.question,
            timings=timings,
            error=str(exc),
        )


async def _run_full_pipeline(
    request: DebugFullPipelineRequest,
    total_start: float,
    timings: list[DebugTimingItem],
) -> DebugFullPipelineResponse:
    t0 = time.perf_counter()
    session = await _load_session(request.session_id)
    timings.append(DebugTimingItem(stage="load_session", ms=_elapsed_ms(t0)))

    session_before = session.to_dict()
    preview_session = SoolChatSession.from_dict(_clone_dict(session_before))

    engine = await get_engine_async()
    domain = engine.resolve_domain(request.question, preview_session)
    context_resolver = engine.get_context_resolver(domain)
    preview_session = engine.scope_session(preview_session, domain)

    t1 = time.perf_counter()
    context = context_resolver.resolve_context(request.question, preview_session)
    timings.append(DebugTimingItem(stage="context_resolution", ms=_elapsed_ms(t1)))
    followup_reason = _followup_reason(context, preview_session)

    semantic_router_used = False
    route_question = context.route_question or request.question
    if context.context_type != "SELECTION":
        t2 = time.perf_counter()
        preview_rule_route = engine.rule_route(route_question, session=preview_session, domain=domain)
        rule_route_ms = _elapsed_ms(t2)
        timings.append(DebugTimingItem(stage="rule_route_preview", ms=rule_route_ms))

        if preview_rule_route.intent == SoolIntent.UNKNOWN:
            t3 = time.perf_counter()
            engine.route(route_question, session=preview_session, domain=domain)
            semantic_route_ms = _elapsed_ms(t3)
            semantic_router_used = True
            timings.append(DebugTimingItem(stage="semantic_route_preview", ms=semantic_route_ms))

    t4 = time.perf_counter()
    result = engine.handle_request(session, request.question, run_llm=request.run_llm)
    timings.append(DebugTimingItem(stage="handle_request", ms=_elapsed_ms(t4)))

    if request.save_session:
        t5 = time.perf_counter()
        await _save_session(request.session_id, session)
        timings.append(DebugTimingItem(stage="save_session", ms=_elapsed_ms(t5)))
        t6 = time.perf_counter()
        await persist_chat_turn(
            session_id=request.session_id,
            user_id=request.user_id,
            question=request.question,
            answer=result.answer,
            answer_type=result.answer_type,
            llm_generated=result.llm_generated,
            intent=result.route.intent,
            is_followup=(result.retrieval or {}).get("is_followup", False),
            reference_recipe_ids=(result.retrieval or {}).get("reference_recipe_ids", []),
            retrieval=result.retrieval,
            timings=result.timings,
        )
        timings.append(DebugTimingItem(stage="persist_chat", ms=_elapsed_ms(t6)))

    timings.extend(_pipeline_timing_items(result.timings))
    timings.append(DebugTimingItem(stage="total", ms=_elapsed_ms(total_start)))

    retrieval = None
    if result.retrieval:
        retrieval = DebugRetrievalState(
            refined_query=result.retrieval.get("refined_query", request.question),
            is_followup=result.retrieval.get("is_followup", False),
            domain=result.retrieval.get("domain"),
            rag_used=result.retrieval.get("rag_used", False),
            selected_index=result.retrieval.get("selected_index"),
            context_type=result.retrieval.get("context_type"),
            followup_reason=result.retrieval.get("followup_reason"),
            route_question=result.retrieval.get("route_question"),
            search_question=result.retrieval.get("search_question"),
            reference_recipe_ids=result.retrieval.get("reference_recipe_ids", []),
            target_recipe_id=result.retrieval.get("target_recipe_id"),
            docs=[DebugRetrievalDoc(**doc) for doc in result.retrieval.get("docs", [])],
            elapsed_ms=result.timings.get("retrieve_ms"),
        )

    final_route = _route_state(result.route, result.timings.get("route_ms"))
    return DebugFullPipelineResponse(
        ok=True,
        session_id=request.session_id,
        question=request.question,
        answer=result.answer,
        intent=result.route.intent,
        is_followup=(result.retrieval or {}).get("is_followup", False),
        followup_reason=followup_reason,
        llm_generated=result.llm_generated,
        rag_called=("retrieve_ms" in result.timings),
        answer_type=result.answer_type,
        reference_recipe_ids=(result.retrieval or {}).get("reference_recipe_ids", []),
        cached_recipe_id_before=session_before.get("current_recipe_id"),
        cached_recipe_id_after=session.current_recipe_id,
        route=final_route,
        retrieval=retrieval,
        timings=timings,
        debug=DebugFullPipelineDebug(
            context_type=context.context_type,
            followup_reason=followup_reason,
            route_question=route_question,
            search_question=context.search_question,
            target_recipe_id=context.target_recipe_id,
            semantic_router_used=semantic_router_used,
            qa_cache_hit=False,
            qa_cache_similarity=None,
            session_snapshot_before=session_before,
            session_snapshot_after=session.to_dict(),
        ),
    )


@router.post(
    "/batch",
    response_model=DebugBatchResponse,
    summary="Chatbot 디버깅용 질문 배치 테스트",
    description="여러 질문을 한 번에 실행해서 intent 예측, LLM 호출 여부, 응답 타입, 소요 시간을 확인합니다.",
)
async def batch(request: DebugBatchRequest):
    try:
        questions = _load_questions(request)
        engine = await get_engine_async()
        results = []
        correct_count = 0
        evaluated = 0

        sessions: dict[str, SoolChatSession] = {}

        for idx, item in enumerate(questions, 1):
            try:
                session_key = item.session_id or f"__batch_item_{idx}"
                if item.reset_session or session_key not in sessions:
                    sessions[session_key] = SoolChatSession(session_id=session_key)
                session = sessions[session_key]
                cached_recipe_id_before = session.current_recipe_id

                result = engine.handle_request(session, item.question, run_llm=request.run_llm)
                predicted = result.route.intent
                retrieval = result.retrieval or {}
                correct = None
                if item.expected_intent:
                    evaluated += 1
                    correct = item.expected_intent == predicted
                    if correct:
                        correct_count += 1
                results.append(
                    DebugBatchItemResult(
                        id=item.id,
                        session_id=item.session_id,
                        question=item.question,
                        expected_intent=item.expected_intent,
                        predicted_intent=predicted,
                        correct=correct,
                        is_followup=bool(retrieval.get("is_followup", False)),
                        context_type=retrieval.get("context_type"),
                        followup_reason=retrieval.get("followup_reason"),
                        rag_called="retrieve_ms" in result.timings,
                        cached_recipe_id_before=cached_recipe_id_before,
                        cached_recipe_id_after=session.current_recipe_id,
                        reference_recipe_ids=retrieval.get("reference_recipe_ids") or [],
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
                        session_id=item.session_id,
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


@router.post(
    "/batch/detail",
    response_model=DebugDetailBatchResponse,
    summary="Chatbot 디버깅용 세션 연계 상세 테스트",
    description="데이터셋 질문을 한 세션에서 순차 실행해서 follow-up, intent 예측, RAG 호출, 응답 시간을 함께 확인합니다.",
)
async def batch_detail(request: DebugDetailBatchRequest):
    try:
        questions = _load_detail_questions(request)
        engine = await get_engine_async()
        session = SoolChatSession(session_id="debug-detail-batch-session")
        results = []
        correct_count = 0
        evaluated = 0
        unknown_count = 0

        for item in questions:
            started_at = time.perf_counter()
            try:
                result = engine.handle_request(session, item.question, run_llm=request.run_llm)
                predicted = result.route.intent
                retrieval = result.retrieval or {}
                correct = None
                if item.expected_intent:
                    evaluated += 1
                    correct = item.expected_intent == predicted
                    if correct:
                        correct_count += 1
                if predicted == SoolIntent.UNKNOWN:
                    unknown_count += 1

                total_time = result.timings.get("total_ms")
                if total_time is None:
                    total_time = _elapsed_ms(started_at)

                results.append(
                    DebugDetailBatchItemResult(
                        id=item.id,
                        question=item.question,
                        answer=result.answer,
                        is_modern=item.is_modern,
                        expected_intent=item.expected_intent,
                        predicted_intent=predicted,
                        correct=correct,
                        is_followup=bool(retrieval.get("is_followup", False)),
                        rag_called="retrieve_ms" in result.timings,
                        llm_called=result.llm_generated,
                        reference_recipe_ids=retrieval.get("reference_recipe_ids") or [],
                        total_time=total_time,
                    )
                )
            except Exception as exc:
                results.append(
                    DebugDetailBatchItemResult(
                        id=item.id,
                        question=item.question,
                        is_modern=item.is_modern,
                        expected_intent=item.expected_intent,
                        error=str(exc),
                    )
                )

        accuracy = round(correct_count / evaluated, 4) if evaluated else None
        return DebugDetailBatchResponse(
            ok=True,
            total=len(questions),
            evaluated=evaluated,
            correct=correct_count if evaluated else None,
            unknown=unknown_count,
            accuracy=accuracy,
            results=results,
        )
    except Exception as exc:
        return DebugDetailBatchResponse(
            ok=False,
            total=0,
            evaluated=0,
            correct=None,
            unknown=0,
            accuracy=None,
            results=[],
            error=str(exc),
        )


@router.get(
    "/chat-logs/users/{user_id}",
    response_model=DebugChatLogListResponse,
    summary="Chatbot 디버깅용 유저별 채팅 목록 조회",
    description="ai_logs 기준으로 특정 유저의 질문/답변, AI 로그, 소요 시간, LLM 호출 여부, intent, follow-up 여부를 조회합니다.",
)
async def get_chat_logs_by_user(
    user_id: int,
    skip: int = Query(default=0, ge=0, description="건너뛸 로그 수"),
    limit: int = Query(default=50, ge=1, le=500, description="조회할 최대 로그 수"),
):
    return await _get_chat_logs({"user_id": user_id}, skip=skip, limit=limit)


@router.get(
    "/chat-logs/sessions/{session_id}",
    response_model=DebugChatLogListResponse,
    summary="Chatbot 디버깅용 세션별 채팅 목록 조회",
    description="ai_logs 기준으로 특정 세션의 질문/답변, AI 로그, 소요 시간, LLM 호출 여부, intent, follow-up 여부를 조회합니다.",
)
async def get_chat_logs_by_session(
    session_id: str,
    skip: int = Query(default=0, ge=0, description="건너뛸 로그 수"),
    limit: int = Query(default=50, ge=1, le=500, description="조회할 최대 로그 수"),
):
    return await _get_chat_logs({"session_id": session_id}, skip=skip, limit=limit)


async def _get_chat_logs(query: dict, skip: int, limit: int) -> DebugChatLogListResponse:
    if db_client.db is None:
        return DebugChatLogListResponse(
            ok=False,
            count=0,
            skip=skip,
            limit=limit,
            error="MongoDB 연결이 준비되지 않았습니다.",
        )

    collection = db_client.db["ai_logs"]
    count = await collection.count_documents(query)
    cursor = collection.find(query).sort("created_at", -1).skip(skip).limit(limit)
    logs = [_chat_log_item(_serialize_mongo_doc(doc)) async for doc in cursor]
    return DebugChatLogListResponse(ok=True, count=count, skip=skip, limit=limit, data=logs)


def _chat_log_item(doc: dict) -> DebugChatLogItem:
    ai_metadata = doc.get("ai_metadata") or {}
    timings = ai_metadata.get("timings") or {}
    total_ms = timings.get("total_ms")
    if total_ms is None:
        total_ms = sum(value for value in timings.values() if isinstance(value, (int, float)))

    return DebugChatLogItem(
        session_id=doc.get("session_id"),
        user_id=doc.get("user_id"),
        question=doc.get("question"),
        answer=doc.get("answer"),
        ai_logs={
            "log_id": doc.get("log_id"),
            "retrieval": doc.get("retrieval"),
            "ai_metadata": ai_metadata,
        },
        total_sec=round(total_ms / 1000, 3) if isinstance(total_ms, (int, float)) else None,
        llm_called=bool(ai_metadata.get("llm_generated", False)),
        intent_type=ai_metadata.get("intent"),
        is_followup=bool(ai_metadata.get("is_followup", False)),
        created_at=doc.get("created_at"),
    )


def _serialize_mongo_doc(value):
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, list):
        return [_serialize_mongo_doc(item) for item in value]
    if isinstance(value, dict):
        return {key: _serialize_mongo_doc(item) for key, item in value.items()}
    return value


def _route_state(route: RouteResult, elapsed_ms: float | None = None) -> DebugRouteState:
    return DebugRouteState(
        intent=route.intent,
        confidence=route.confidence,
        target_title=route.target_title,
        target_source=route.target_source,
        found_titles=route.found_titles,
        found_sources=route.found_sources,
        router_type=route.router_type,
        elapsed_ms=elapsed_ms,
    )


def _token_usage_state(token_usage) -> DebugTokenUsage | None:
    if token_usage is None:
        return None
    if isinstance(token_usage, dict):
        return DebugTokenUsage(**token_usage)
    return DebugTokenUsage(**asdict(token_usage))


def _pipeline_timing_items(timings: dict[str, float]) -> list[DebugTimingItem]:
    ordered_stages = ["route_ms", "retrieve_ms", "answer_ms", "total_ms"]
    items = []
    for stage in ordered_stages:
        if stage in timings:
            items.append(DebugTimingItem(stage=stage, ms=timings[stage]))
    return items


def _clone_dict(data: dict):
    return json.loads(json.dumps(data, ensure_ascii=False))


def _followup_reason(context, session: SoolChatSession) -> str:
    if context.context_type == "SELECTION":
        return "WAITING_FOR_SELECTION"
    if context.context_type == "RESULT_LIST" and context.is_contextual:
        return "LAST_RESULTS_SCOPE"
    if context.context_type == "RECIPE" and context.is_contextual and session.current_recipe_id:
        return "CURRENT_RECIPE_CONTEXT"
    if context.context_type == "RECIPE" and not context.is_contextual and context.target_recipe_id:
        return "EXPLICIT_RECIPE_IN_QUESTION"
    return "NONE"


def _session_key(session_id: str) -> str:
    return f"ai:chat:session:{session_id}"


async def _load_session(session_id: str) -> SoolChatSession:
    if not redis_cache.client:
        raise RuntimeError("Redis is not connected.")
    raw = await redis_cache.client.get(_session_key(session_id))
    if not raw:
        return SoolChatSession(session_id=session_id)
    try:
        session = SoolChatSession.from_dict(json.loads(raw))
        session.bind_session_id(session_id)
        log.info("Redis session payload verified: session_id=%s", session_id)
        return session
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid Redis session payload: {session_id}") from exc
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc


async def _save_session(session_id: str, session: SoolChatSession):
    if not redis_cache.client:
        raise RuntimeError("Redis is not connected.")
    try:
        session.bind_session_id(session_id)
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc
    await redis_cache.client.set(
        _session_key(session_id),
        json.dumps(session.to_dict(), ensure_ascii=False),
        ex=SESSION_TTL_SECONDS,
    )


def _load_questions(request: DebugBatchRequest):
    if request.questions:
        return request.questions
    if not request.dataset_path:
        raise ValueError("questions or dataset_path is required")
    return _load_dataset_items(request.dataset_path, DebugQuestionItem)


def _load_detail_questions(request: DebugDetailBatchRequest):
    return _load_dataset_items(request.dataset_path, DebugDetailQuestionItem)


def _load_dataset_items(dataset_path: str, item_model):
    path = resolve_ai_path(dataset_path)
    if not _is_relative_to(path.resolve(), AI_DIR.resolve()):
        raise ValueError("dataset_path must stay inside the ai directory")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [item_model(**item) for item in data]


def _is_relative_to(path: Path, base: Path):
    try:
        path.relative_to(base)
        return True
    except ValueError:
        return False


def _elapsed_ms(start: float):
    return round((time.perf_counter() - start) * 1000, 2)

"""
v2 파이프라인 최상위 오케스트레이션.

담당 역할:
- v2 파이프라인의 도메인별 리소스 초기화
- 분석, 검색, 답변, 세션 갱신 흐름 조율
- 엔진 경계에서 기존 API 호환 유지

하지 않는 일:
- 저수준 질문 해석 규칙 처리
- 검색 및 리랭크 내부 구현
- 세부 답변 템플릿 작성
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass

from app.ai.sool_pipeline_v2.analysis import AnalysisService
from app.ai.sool_pipeline_v2.answering import AnsweringService
from app.ai.sool_pipeline_v2.data import PipelineData, load_pipeline_data, recipe_collection_name
from app.ai.sool_pipeline_v2.indexing import ensure_indices
from app.ai.sool_pipeline_v2.lookup import DirectLookupServiceV2
from app.ai.sool_pipeline_v2.models import (
    PipelineResult,
    QueryType,
    RouteResult,
    ScopeType,
    SoolDomain,
    legacy_intent_from_query_type,
)
from app.ai.sool_pipeline_v2.retrieval import RetrievalService, build_retrieval_plan
from app.ai.sool_pipeline_v2.session import (
    SoolChatSessionV2,
    update_current_from_docs,
    update_current_from_recipe,
    update_current_from_scope,
    update_last_results_from_docs,
)
from app.core.config import settings


log = logging.getLogger("uvicorn.error")


@dataclass
class DomainResourcesV2:
    pipeline_data: PipelineData
    raw_data: list[dict]
    lookup: DirectLookupServiceV2
    retrieval: RetrievalService | None = None


class SoolMasterEngineV2:
    def __init__(
        self,
        traditional_pipeline_data: PipelineData,
        modern_pipeline_data: PipelineData,
        load_rag: bool = False,
    ):
        self.analysis_service = AnalysisService(traditional_pipeline_data, modern_pipeline_data)
        self.answering_service = AnsweringService()
        self.resources_by_domain = {
            SoolDomain.TRADITIONAL: self._build_resources(SoolDomain.TRADITIONAL, traditional_pipeline_data),
            SoolDomain.MODERN: self._build_resources(SoolDomain.MODERN, modern_pipeline_data),
        }
        if load_rag:
            for domain in self.resources_by_domain:
                self.resources_by_domain[domain].retrieval = self._create_retrieval_service(domain)

    def _build_resources(self, domain: str, pipeline_data: PipelineData) -> DomainResourcesV2:
        return DomainResourcesV2(
            pipeline_data=pipeline_data,
            raw_data=pipeline_data.recipes,
            lookup=DirectLookupServiceV2(pipeline_data.recipes),
        )

    def _get_resources(self, domain: str) -> DomainResourcesV2:
        return self.resources_by_domain.get(domain, self.resources_by_domain[SoolDomain.TRADITIONAL])

    def _create_retrieval_service(self, domain: str) -> RetrievalService:
        ensure_indices(domain)
        resources = self._get_resources(domain)
        if domain == SoolDomain.MODERN:
            return RetrievalService(
                recipes=resources.raw_data,
                ingredients=resources.pipeline_data.ingredients,
                mapping_data=resources.pipeline_data.mapping_data,
                faiss_index_dir=settings.modern_faiss_index_dir,
                faiss_index_name=settings.modern_faiss_index_name,
                bm25_pkl_path=settings.modern_bm25_pkl_path,
                domain=SoolDomain.MODERN,
            )
        return RetrievalService(
            recipes=resources.raw_data,
            ingredients=resources.pipeline_data.ingredients,
            mapping_data=resources.pipeline_data.mapping_data,
            domain=SoolDomain.TRADITIONAL,
        )

    def _get_retrieval_service(self, domain: str) -> RetrievalService:
        resources = self._get_resources(domain)
        if not resources.retrieval:
            resources.retrieval = self._create_retrieval_service(domain)
        return resources.retrieval

    def handle_request(
        self,
        session: SoolChatSessionV2,
        question: str,
        run_llm: bool = True,
    ) -> PipelineResult:
        timings: dict[str, float] = {}
        total_start = time.perf_counter()
        log.info('[service] engine_request_start session_id=%s question="%s"', session.session_id, question)

        analysis_started_at = time.perf_counter()
        analysis, scope = self.analysis_service.analyze(question, session)
        timings["analysis_ms"] = self._elapsed_ms(analysis_started_at)
        previous_domain = session.current_domain
        if previous_domain and previous_domain != analysis.domain:
            session.reset_for_domain_change(analysis.domain)
            analysis_started_at = time.perf_counter()
            analysis, scope = self.analysis_service.analyze(question, session)
            timings["analysis_ms"] = self._elapsed_ms(analysis_started_at)
        log.info(
            "[service] analysis_done session_id=%s domain=%s scope=%s query_type=%s titles=%s sources=%s include=%s exclude=%s attribute_keys=%s analysis_ms=%s",
            session.session_id,
            analysis.domain,
            scope.scope_type,
            analysis.query_type,
            len(analysis.entities.titles),
            len(analysis.entities.sources),
            analysis.constraints.include_ingredients,
            analysis.constraints.exclude_ingredients,
            analysis.constraints.attribute_keys,
            timings.get("analysis_ms"),
        )

        resources = self._get_resources(analysis.domain)

        if scope.scope_type == ScopeType.SELECTION:
            selection_started_at = time.perf_counter()
            recipe, message = resources.lookup.handle_selection(session, question)
            timings["selection_ms"] = self._elapsed_ms(selection_started_at)
            answer = message or self.answering_service.formatter.direct_recipe(recipe)
            legacy_intent = legacy_intent_from_query_type(QueryType.SIMPLE_LOOKUP)
            route = RouteResult(
                intent=legacy_intent,
                confidence=analysis.confidence,
                target_title=recipe.get("title") if recipe else None,
                target_source=(recipe.get("source") or recipe.get("book_name")) if recipe else None,
            )
            if recipe:
                update_current_from_recipe(session, recipe, legacy_intent, question, domain=analysis.domain)
            session.current_domain = analysis.domain
            session.update(question, answer)
            timings["total_ms"] = self._elapsed_ms(total_start)
            log.info(
                "[service] selection_done session_id=%s recipe_id=%s answer_type=direct_lookup selection_ms=%s total_ms=%s",
                session.session_id,
                recipe.get("recipe_id") if recipe else None,
                timings.get("selection_ms"),
                timings.get("total_ms"),
            )
            return PipelineResult(question, answer, route, False, "direct_lookup", timings=timings)

        if analysis.query_type == QueryType.SIMPLE_LOOKUP and (analysis.entities.titles or analysis.entities.sources):
            title = analysis.entities.titles[0] if analysis.entities.titles else None
            source = analysis.entities.sources or None
            lookup_started_at = time.perf_counter()
            recipe, message = resources.lookup.lookup(session, title=title, source=source)
            timings["lookup_ms"] = self._elapsed_ms(lookup_started_at)
            legacy_intent = legacy_intent_from_query_type(analysis.query_type)
            route = RouteResult(
                intent=legacy_intent,
                confidence=analysis.confidence,
                target_title=title,
                target_source=analysis.entities.sources[0] if analysis.entities.sources else None,
                found_titles=list(analysis.entities.titles),
                found_sources=list(analysis.entities.sources),
            )
            if message:
                session.current_domain = analysis.domain
                session.update(question, message)
                timings["total_ms"] = self._elapsed_ms(total_start)
                log.info(
                    '[service] lookup_selection_required session_id=%s title="%s" source="%s" lookup_ms=%s total_ms=%s',
                    session.session_id,
                    title,
                    analysis.entities.sources[0] if analysis.entities.sources else None,
                    timings.get("lookup_ms"),
                    timings.get("total_ms"),
                )
                return PipelineResult(question, message, route, False, "selection_required", timings=timings)
            if recipe:
                answer = self.answering_service.formatter.direct_recipe(recipe)
                update_current_from_recipe(session, recipe, legacy_intent, question, domain=analysis.domain)
                session.current_domain = analysis.domain
                session.update(question, answer)
                timings["total_ms"] = self._elapsed_ms(total_start)
                log.info(
                    '[service] lookup_done session_id=%s title="%s" source="%s" recipe_id=%s lookup_ms=%s total_ms=%s',
                    session.session_id,
                    title,
                    analysis.entities.sources[0] if analysis.entities.sources else None,
                    recipe.get("recipe_id"),
                    timings.get("lookup_ms"),
                    timings.get("total_ms"),
                )
                return PipelineResult(question, answer, route, False, "direct_lookup", timings=timings)

        if analysis.query_type in [QueryType.GREETING, QueryType.HELP, QueryType.OUT_OF_DOMAIN, QueryType.UNKNOWN]:
            answer_result = self.answering_service.answer(
                question=question,
                analysis=analysis,
                docs=[],
                recipe=None,
                run_llm=False,
            )
            legacy_intent = legacy_intent_from_query_type(analysis.query_type)
            route = RouteResult(
                intent=legacy_intent,
                confidence=analysis.confidence,
                target_title=scope.target_title or (analysis.entities.titles[0] if analysis.entities.titles else None),
                target_source=scope.target_source or (analysis.entities.sources[0] if analysis.entities.sources else None),
                found_titles=list(analysis.entities.titles),
                found_sources=list(analysis.entities.sources),
            )
            session.current_domain = analysis.domain
            session.update(question, answer_result.answer)
            timings["answer_ms"] = 0.0
            timings["total_ms"] = self._elapsed_ms(total_start)
            log.info(
                "[service] fixed_answer_done session_id=%s query_type=%s total_ms=%s",
                session.session_id,
                analysis.query_type,
                timings.get("total_ms"),
            )
            return PipelineResult(
                question=question,
                answer=answer_result.answer,
                route=route,
                llm_generated=False,
                answer_type=answer_result.answer_type,
                timings=timings,
                retrieval=None,
            )

        if analysis.query_type == QueryType.RATIO_CALCULATION:
            answer_recipe = self._resolve_answer_recipe(scope, [], analysis.domain)
            legacy_intent = legacy_intent_from_query_type(analysis.query_type)
            route = RouteResult(
                intent=legacy_intent,
                confidence=analysis.confidence,
                target_title=scope.target_title or (analysis.entities.titles[0] if analysis.entities.titles else None),
                target_source=scope.target_source or (analysis.entities.sources[0] if analysis.entities.sources else None),
                found_titles=list(analysis.entities.titles),
                found_sources=list(analysis.entities.sources),
            )
            t1 = time.perf_counter()
            if not answer_recipe:
                answer_text = self.answering_service.formatter.ratio_anchor_required()
                answer_result = None
            else:
                answer_result = self.answering_service.answer(
                    question=question,
                    analysis=analysis,
                    docs=[],
                    recipe=answer_recipe,
                    run_llm=False,
                )
                timings.update(answer_result.timings)
                answer_text = answer_result.answer
            timings["answer_ms"] = self._elapsed_ms(t1)
            final_answer = f"{answer_text}\n\n---\n질문 분류: {route.intent} (confidence={route.confidence:.2f})"
            if answer_recipe:
                update_current_from_scope(session, scope, analysis.query_type, analysis.search_query or question, domain=analysis.domain)
            session.current_domain = analysis.domain
            session.update(question, final_answer)
            timings["total_ms"] = self._elapsed_ms(total_start)
            log.info(
                "[service] ratio_done session_id=%s target_recipe_id=%s anchored=%s answer_ms=%s total_ms=%s",
                session.session_id,
                scope.target_recipe_id,
                bool(answer_recipe),
                timings.get("answer_ms"),
                timings.get("total_ms"),
            )
            return PipelineResult(
                question=question,
                answer=final_answer,
                route=route,
                llm_generated=False,
                answer_type=answer_result.answer_type if answer_result else "ratio_anchor_required",
                timings=timings,
                retrieval=None,
            )

        docs: list = []
        refined_query = analysis.search_query or question
        t0 = time.perf_counter()
        retrieval_service = self._get_retrieval_service(analysis.domain)
        plan = build_retrieval_plan(analysis)
        log.info(
            '[service] retrieval_start session_id=%s query_type=%s search_query="%s" candidate_strategy=%s rerank_strategy=%s target_recipe_ids=%s',
            session.session_id,
            analysis.query_type,
            plan.search_query,
            plan.candidate_strategy,
            plan.rerank_strategy,
            plan.target_recipe_ids,
        )
        refined_query, docs = retrieval_service.retrieve(analysis, plan)
        timings["retrieve_ms"] = self._elapsed_ms(t0)
        top_titles = [getattr(doc, "metadata", {}).get("title") for doc in docs[:3]]
        log.info(
            "[service] retrieval_done session_id=%s docs=%s top_titles=%s retrieve_ms=%s",
            session.session_id,
            len(docs),
            top_titles,
            timings.get("retrieve_ms"),
        )

        answer_recipe = self._resolve_answer_recipe(scope, docs, analysis.domain)
        t1 = time.perf_counter()
        answer_result = self.answering_service.answer(
            question=question,
            analysis=analysis,
            docs=docs,
            recipe=answer_recipe,
            run_llm=run_llm,
        )
        timings.update(answer_result.timings)
        timings["answer_ms"] = self._elapsed_ms(t1)
        log.info(
            "[service] answer_done session_id=%s answer_type=%s llm_called=%s llm_ms=%s answer_ms=%s",
            session.session_id,
            answer_result.answer_type,
            answer_result.llm_called,
            timings.get("llm_ms"),
            timings.get("answer_ms"),
        )

        legacy_intent = legacy_intent_from_query_type(analysis.query_type)
        route = RouteResult(
            intent=legacy_intent,
            confidence=analysis.confidence,
            target_title=scope.target_title or (analysis.entities.titles[0] if analysis.entities.titles else None),
            target_source=scope.target_source or (analysis.entities.sources[0] if analysis.entities.sources else None),
            found_titles=list(analysis.entities.titles),
            found_sources=list(analysis.entities.sources),
        )

        final_answer = answer_result.answer
        if answer_result.evidence:
            final_answer = f"{final_answer}\n\n---\n응답 방식: {answer_result.answer_type}\n{answer_result.evidence}"
        final_answer = f"{final_answer}\n\n---\n질문 분류: {route.intent} (confidence={route.confidence:.2f})"

        update_current_from_scope(session, scope, analysis.query_type, refined_query, domain=analysis.domain)
        update_current_from_docs(session, docs, analysis.query_type, refined_query, domain=analysis.domain)
        update_last_results_from_docs(session, docs, analysis.query_type, refined_query, domain=analysis.domain)
        session.current_domain = analysis.domain
        session.update(question, final_answer)

        retrieval_payload = None
        if analysis.query_type not in [QueryType.GREETING, QueryType.HELP, QueryType.OUT_OF_DOMAIN, QueryType.UNKNOWN, QueryType.RATIO_CALCULATION]:
            retrieval_service = self._get_retrieval_service(analysis.domain)
            retrieval_payload = {
                "refined_query": refined_query,
                "is_followup": scope.is_contextual,
                "domain": analysis.domain,
                "collection": recipe_collection_name(analysis.domain),
                "rag_used": True,
                "selected_index": settings.modern_faiss_index_name if analysis.domain == SoolDomain.MODERN else "index",
                "context_type": scope.scope_type,
                "followup_reason": self._followup_reason(scope),
                "route_question": scope.route_question or question,
                "search_question": analysis.search_query or question,
                "reference_recipe_ids": self._reference_recipe_ids(scope, docs),
                "target_recipe_id": scope.target_recipe_id,
                "docs": retrieval_service.docs_to_payload(docs),
                "query_type": analysis.query_type,
            }

        timings["total_ms"] = self._elapsed_ms(total_start)
        log.info(
            "[service] engine_request_done session_id=%s intent=%s followup=%s total_ms=%s",
            session.session_id,
            route.intent,
            retrieval_payload.get("is_followup") if retrieval_payload else False,
            timings.get("total_ms"),
        )
        return PipelineResult(
            question=question,
            answer=final_answer,
            route=route,
            llm_generated=answer_result.llm_called,
            answer_type=answer_result.answer_type,
            token_usage=answer_result.token_usage,
            timings=timings,
            retrieval=retrieval_payload,
        )

    def _resolve_answer_recipe(self, scope, docs: list, domain: str) -> dict | None:
        target_recipe_id = scope.target_recipe_id
        if not target_recipe_id and docs:
            target_recipe_id = getattr(docs[0], "metadata", {}).get("recipe_id")
        if not target_recipe_id:
            return None
        resources = self._get_resources(domain)
        for recipe in resources.raw_data:
            if str(recipe.get("recipe_id")) == str(target_recipe_id):
                return recipe
        return None

    @staticmethod
    def _followup_reason(scope) -> str:
        if scope.scope_type == ScopeType.SELECTION:
            return "WAITING_FOR_SELECTION"
        if scope.scope_type == ScopeType.LAST_RESULTS and scope.is_contextual:
            return "LAST_RESULTS_SCOPE"
        if scope.scope_type == ScopeType.CURRENT_RECIPE and scope.is_contextual:
            return "CURRENT_RECIPE_CONTEXT"
        if scope.scope_type == ScopeType.EXPLICIT_RECIPE and scope.target_recipe_id:
            return "EXPLICIT_RECIPE_IN_QUESTION"
        return "NONE"

    @staticmethod
    def _reference_recipe_ids(scope, docs: list) -> list[str]:
        recipe_ids: list[str] = []

        def add_recipe_id(value):
            if value is None:
                return
            recipe_id = str(value)
            if recipe_id not in recipe_ids:
                recipe_ids.append(recipe_id)

        add_recipe_id(scope.target_recipe_id)
        for doc in docs or []:
            add_recipe_id(getattr(doc, "metadata", {}).get("recipe_id"))
        return recipe_ids

    @staticmethod
    def _elapsed_ms(start: float) -> float:
        return round((time.perf_counter() - start) * 1000, 2)


_engine_v2: SoolMasterEngineV2 | None = None
_engine_v2_lock = asyncio.Lock()


def get_engine_v2() -> SoolMasterEngineV2:
    global _engine_v2
    if _engine_v2 is None:
        raise RuntimeError("v2 엔진이 초기화되지 않았습니다. get_engine_v2_async()를 사용해야 합니다.")
    return _engine_v2


async def get_engine_v2_async() -> SoolMasterEngineV2:
    global _engine_v2
    if _engine_v2 is not None:
        return _engine_v2

    async with _engine_v2_lock:
        if _engine_v2 is None:
            traditional_pipeline_data = await load_pipeline_data(SoolDomain.TRADITIONAL)
            modern_pipeline_data = await load_pipeline_data(SoolDomain.MODERN)
            _engine_v2 = SoolMasterEngineV2(traditional_pipeline_data, modern_pipeline_data)
    return _engine_v2


def reset_rag_engine_cache_v2(domain: str | None = None) -> None:
    if _engine_v2 is None:
        return
    if domain in (None, SoolDomain.TRADITIONAL):
        _engine_v2.resources_by_domain[SoolDomain.TRADITIONAL].retrieval = None
    if domain in (None, SoolDomain.MODERN):
        _engine_v2.resources_by_domain[SoolDomain.MODERN].retrieval = None

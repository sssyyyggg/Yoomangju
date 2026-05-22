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
import copy
import logging
import re
import time
from dataclasses import dataclass
from dataclasses import replace

from app.ai.sool_pipeline_v2.analysis import AnalysisService
from app.ai.sool_pipeline_v2.answering import AnsweringService, verify_question_v2
from app.ai.sool_pipeline_v2.data import (
    PipelineData,
    load_pipeline_data,
    recipe_collection_name,
    refresh_ingredient_alias_cache,
)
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
                ingredient_category_map=resources.pipeline_data.ingredient_category_map,
                faiss_index_dir=settings.modern_faiss_index_dir,
                faiss_index_name=settings.modern_faiss_index_name,
                bm25_pkl_path=settings.modern_bm25_pkl_path,
                domain=SoolDomain.MODERN,
            )
        return RetrievalService(
            recipes=resources.raw_data,
            ingredients=resources.pipeline_data.ingredients,
            mapping_data=resources.pipeline_data.mapping_data,
            ingredient_category_map=resources.pipeline_data.ingredient_category_map,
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
        domain: str | None = None,
        run_llm: bool = True,
    ) -> PipelineResult:
        timings: dict[str, float] = {}
        total_start = time.perf_counter()
        log.info('[service] engine_request_start session_id=%s question="%s"', session.session_id, question)

        analysis_started_at = time.perf_counter()
        analysis, scope = self.analysis_service.analyze(question, session, forced_domain=domain)
        timings["analysis_ms"] = self._elapsed_ms(analysis_started_at)
        previous_domain = session.current_domain
        if previous_domain and previous_domain != analysis.domain and scope.scope_type != ScopeType.SELECTION:
            session.reset_for_domain_change(analysis.domain)
            analysis_started_at = time.perf_counter()
            analysis, scope = self.analysis_service.analyze(question, session, forced_domain=domain)
            timings["analysis_ms"] = self._elapsed_ms(analysis_started_at)
        verifier_message = None
        verifier_called = False
        verified_query_type = None
        if run_llm and self._should_run_verifier(question, analysis, scope):
            verifier_called = True
            verifier_started_at = time.perf_counter()
            verification = verify_question_v2(
                question=question,
                analysis=analysis,
                session_context=self._verification_context(session, scope),
            )
            timings["verifier_ms"] = self._elapsed_ms(verifier_started_at)
            if verification:
                log.info(
                    "[service] verifier_done session_id=%s original_query_type=%s verified_query_type=%s domain_related=%s verifier_ms=%s",
                    session.session_id,
                    analysis.query_type,
                    verification.query_type,
                    verification.is_domain_related,
                    timings.get("verifier_ms"),
                )
                if verification.needs_clarification and verification.clarification_message:
                    verifier_message = verification.clarification_message
                verified_query_type = verification.query_type
                analysis = self._apply_verification(analysis, verification)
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
            selection_query_type = QueryType.PROCEDURE_DETAIL if recipe else QueryType.SIMPLE_LOOKUP
            legacy_intent = legacy_intent_from_query_type(selection_query_type)
            route = RouteResult(
                intent=legacy_intent,
                confidence=analysis.confidence,
                target_title=recipe.get("title") if recipe else None,
                target_source=(recipe.get("source") or recipe.get("book_name")) if recipe else None,
            )
            if recipe:
                update_current_from_recipe(session, recipe, legacy_intent, question, domain=analysis.domain)
            session.current_domain = analysis.domain
            if recipe:
                answer = self.answering_service.formatter.sanitize_user_answer(answer)
            session.update(question, answer)
            timings["total_ms"] = self._elapsed_ms(total_start)
            log.info(
                "[service] selection_done session_id=%s recipe_id=%s answer_type=direct_lookup selection_ms=%s total_ms=%s",
                session.session_id,
                recipe.get("recipe_id") if recipe else None,
                timings.get("selection_ms"),
                timings.get("total_ms"),
            )
            return PipelineResult(
                question,
                answer,
                route,
                False,
                "direct_lookup",
                timings=timings,
                debug={"verifier_called": verifier_called, "verified_query_type": verified_query_type},
            )

        if analysis.query_type == QueryType.SIMPLE_LOOKUP:
            title = analysis.entities.titles[0] if analysis.entities.titles else question
            source = analysis.entities.sources or None
            lookup_started_at = time.perf_counter()
            recipe, message, lookup_meta = resources.lookup.lookup(session, title=title, source=source)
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
                return PipelineResult(
                    question,
                    message,
                    route,
                    False,
                    "selection_required",
                    timings=timings,
                    debug={"verifier_called": verifier_called, "verified_query_type": verified_query_type},
                )
            if recipe:
                answer = self.answering_service.formatter.direct_recipe(
                    recipe,
                    alternate_sources=(lookup_meta or {}).get("alternate_sources"),
                )
                answer = self.answering_service.formatter.sanitize_user_answer(answer)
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
                return PipelineResult(
                    question,
                    answer,
                    route,
                    False,
                    "direct_lookup",
                    timings=timings,
                    debug={"verifier_called": verifier_called, "verified_query_type": verified_query_type},
                )

        if analysis.query_type in [QueryType.GREETING, QueryType.HELP, QueryType.OUT_OF_DOMAIN, QueryType.UNKNOWN]:
            if verifier_message:
                answer_result = None
                answer_text = verifier_message
                answer_type = "clarification"
            else:
                answer_result = self.answering_service.answer(
                    question=question,
                    analysis=analysis,
                    docs=[],
                    recipe=None,
                    run_llm=False,
                )
                answer_text = answer_result.answer
                answer_type = answer_result.answer_type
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
            session.invalidate_non_recipe_context()
            answer_text = self.answering_service.formatter.sanitize_user_answer(answer_text)
            session.update(question, answer_text)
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
                answer=answer_text,
                route=route,
                llm_generated=False,
                answer_type=answer_type,
                timings=timings,
                retrieval=None,
                debug={"verifier_called": verifier_called, "verified_query_type": verified_query_type},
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
                    run_llm=run_llm,
                )
                timings.update(answer_result.timings)
                answer_text = answer_result.answer
            timings["answer_ms"] = self._elapsed_ms(t1)
            final_answer = self.answering_service.formatter.sanitize_user_answer(answer_text)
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
                llm_generated=bool(answer_result and answer_result.llm_called),
                answer_type=answer_result.answer_type if answer_result else "ratio_anchor_required",
                timings=timings,
                retrieval=None,
                debug={"verifier_called": verifier_called, "verified_query_type": verified_query_type},
            )

        docs: list = []
        refined_query = analysis.search_query or question
        clarification_message = (
            self._clarify_ambiguous_recipe_targets(question, analysis, scope)
            or self._clarify_compare_targets(question, session, analysis, scope)
        )
        if clarification_message:
            route = RouteResult(
                intent=legacy_intent_from_query_type(analysis.query_type),
                confidence=analysis.confidence,
                target_title=scope.target_title or (analysis.entities.titles[0] if analysis.entities.titles else None),
                target_source=scope.target_source or (analysis.entities.sources[0] if analysis.entities.sources else None),
                found_titles=list(analysis.entities.titles),
                found_sources=list(analysis.entities.sources),
            )
            session.current_domain = analysis.domain
            clarification_message = self.answering_service.formatter.sanitize_user_answer(clarification_message)
            session.update(question, clarification_message)
            timings["answer_ms"] = 0.0
            timings["total_ms"] = self._elapsed_ms(total_start)
            return PipelineResult(
                question=question,
                answer=clarification_message,
                route=route,
                llm_generated=False,
                answer_type="clarification",
                timings=timings,
                retrieval={
                    "refined_query": refined_query,
                    "is_followup": scope.is_contextual,
                    "domain": analysis.domain,
                    "collection": recipe_collection_name(analysis.domain),
                    "rag_used": False,
                    "selected_index": None,
                    "context_type": scope.scope_type,
                    "followup_reason": "COMPARE_TARGET_AMBIGUOUS",
                    "route_question": scope.route_question or question,
                    "search_question": analysis.search_query or question,
                    "reference_recipe_ids": self._reference_recipe_ids(scope, []),
                    "target_recipe_id": scope.target_recipe_id,
                    "docs": [],
                    "query_type": analysis.query_type,
                    "verifier_called": verifier_called,
                    "verified_query_type": verified_query_type,
                },
                debug={"verifier_called": verifier_called, "verified_query_type": verified_query_type},
            )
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
        refined_query, docs, retrieval_debug = retrieval_service.retrieve(analysis, plan)
        if analysis.query_type == QueryType.COMPARE and plan.target_recipe_ids:
            docs = self._order_compare_docs(docs, plan.target_recipe_ids)
        docs = self._recover_docs_from_context(analysis, scope, retrieval_service, docs)
        docs = self._post_process_docs(question, analysis.query_type, docs)
        docs = self._limit_result_docs(analysis.query_type, docs)
        docs = self._with_trs_text_content(docs, retrieval_service)
        timings["retrieve_ms"] = self._elapsed_ms(t0)
        top_titles = [getattr(doc, "metadata", {}).get("title") for doc in docs[:3]]
        log.info(
            "[service] retrieval_done session_id=%s docs=%s top_titles=%s retrieve_ms=%s retrieval_debug=%s",
            session.session_id,
            len(docs),
            top_titles,
            timings.get("retrieve_ms"),
            retrieval_debug,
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
        answer_result = self._validate_answer_alignment(question, analysis, scope, docs, answer_result)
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

        final_answer = self.answering_service.formatter.sanitize_user_answer(answer_result.answer)

        preserve_result_set = scope.scope_type == ScopeType.LAST_RESULTS and analysis.query_type not in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH, QueryType.COMPARE]
        update_current_from_scope(session, scope, analysis.query_type, refined_query, domain=analysis.domain)
        update_current_from_docs(
            session,
            docs,
            analysis.query_type,
            refined_query,
            domain=analysis.domain,
            preserve_result_set=preserve_result_set,
        )
        update_last_results_from_docs(session, docs, analysis.query_type, refined_query, domain=analysis.domain)
        if analysis.query_type == QueryType.COMPARE and len(docs) >= 2:
            left = getattr(docs[0], "metadata", {})
            right = getattr(docs[1], "metadata", {})
            session.compare_context = {
                "left": {
                    "recipe_id": left.get("recipe_id"),
                    "title": left.get("title"),
                    "source": left.get("source"),
                },
                "right": {
                    "recipe_id": right.get("recipe_id"),
                    "title": right.get("title"),
                    "source": right.get("source"),
                },
                "created_at_turn": session.turn_index,
            }
        session.current_domain = analysis.domain
        session.update(question, final_answer)

        retrieval_payload = None
        if analysis.query_type not in [QueryType.GREETING, QueryType.HELP, QueryType.OUT_OF_DOMAIN, QueryType.UNKNOWN, QueryType.RATIO_CALCULATION]:
            retrieval_service = self._get_retrieval_service(analysis.domain)
            modern_query_plan = None
            if docs:
                modern_query_plan = (getattr(docs[0], "metadata", {}) or {}).get("modern_query_plan")
            retrieval_payload = {
                "refined_query": refined_query,
                "is_followup": scope.is_contextual,
                "domain": analysis.domain,
                "collection": recipe_collection_name(analysis.domain),
                "rag_used": True,
                "selected_index": settings.modern_faiss_index_name if analysis.domain == SoolDomain.MODERN else "index",
                "context_type": scope.scope_type,
                "followup_reason": self._followup_reason(scope),
                "scope_reason": self._followup_reason(scope),
                "route_question": scope.route_question or question,
                "search_question": analysis.search_query or question,
                "original_search_query": analysis.original_search_query or question,
                "domain_augmented_query": analysis.search_query or question,
                "domain_anchor_added": analysis.domain_anchor_added,
                "reference_recipe_ids": self._reference_recipe_ids(scope, docs),
                "target_recipe_id": scope.target_recipe_id,
                "docs": retrieval_service.docs_to_payload(docs),
                "query_type": analysis.query_type,
                "verifier_called": verifier_called,
                "verified_query_type": verified_query_type,
                "modern_query_plan": modern_query_plan,
                "retrieval_debug": retrieval_debug,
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
            debug={"verifier_called": verifier_called, "verified_query_type": verified_query_type},
        )

    def _recover_docs_from_context(self, analysis, scope, retrieval_service, docs: list) -> list:
        if docs:
            if analysis.query_type == QueryType.COMPARE and scope.compare_recipes:
                compare_ids = [item.get("recipe_id") for item in scope.compare_recipes if item.get("recipe_id")]
                recovered = retrieval_service.get_docs_by_recipe_ids(compare_ids)
                if recovered:
                    docs = self._merge_docs_preserving_order(docs, recovered)
            return docs

        recipe_ids: list[str] = []
        if scope.compare_recipes:
            recipe_ids.extend([str(item.get("recipe_id")) for item in scope.compare_recipes if item.get("recipe_id")])
        if analysis.entities.recipe_ids:
            recipe_ids.extend([str(recipe_id) for recipe_id in analysis.entities.recipe_ids if recipe_id])
        if scope.target_recipe_id:
            recipe_ids.append(str(scope.target_recipe_id))
        if scope.last_results:
            recipe_ids.extend([str(item.get("recipe_id")) for item in scope.last_results if item.get("recipe_id")])

        recovered = retrieval_service.get_docs_by_recipe_ids(recipe_ids)
        if recovered:
            return recovered

        title_phrases = list(analysis.constraints.compare_targets) + list(analysis.entities.titles)
        if scope.compare_recipes:
            title_phrases.extend([item.get("title") for item in scope.compare_recipes if item.get("title")])
        if scope.target_title:
            title_phrases.append(scope.target_title)
        return retrieval_service.find_docs_by_title_phrases(title_phrases)

    def _validate_answer_alignment(self, question: str, analysis, scope, docs: list, answer_result):
        if analysis.query_type == QueryType.COMPARE:
            expected_titles = [item.get("title") for item in scope.compare_recipes if item.get("title")]
            if len(docs) < 2 and expected_titles:
                return self.answering_service.template_service._compare_insufficient_answer(docs, analysis.domain)
            if len(expected_titles) >= 2:
                mentioned = sum(1 for title in expected_titles[:2] if title and title in answer_result.answer)
                if mentioned == 0 and len(docs) >= 2:
                    return self.answering_service.template_service.answer(question, analysis, docs)

        if analysis.query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL]:
            expected_title = scope.target_title or (analysis.entities.titles[0] if analysis.entities.titles else None)
            if expected_title and docs and expected_title not in answer_result.answer:
                return self.answering_service.template_service.answer(question, analysis, docs)

        if analysis.query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH] and not docs:
            return self.answering_service.template_service.answer(question, analysis, docs)

        return answer_result

    @staticmethod
    def _merge_docs_preserving_order(primary: list, secondary: list) -> list:
        merged: list = []
        seen: set[tuple[str, str]] = set()
        for doc in primary + secondary:
            metadata = getattr(doc, "metadata", {}) or {}
            key = (str(metadata.get("recipe_id") or ""), str(metadata.get("source") or ""))
            if key in seen:
                continue
            seen.add(key)
            merged.append(doc)
        return merged

    @staticmethod
    def _order_compare_docs(docs: list, target_recipe_ids: list[str]) -> list:
        if not docs or not target_recipe_ids:
            return docs

        ordered: list = []
        used_indexes: set[int] = set()
        normalized_target_ids = [str(recipe_id) for recipe_id in target_recipe_ids if recipe_id is not None]

        for recipe_id in normalized_target_ids:
            for index, doc in enumerate(docs):
                if index in used_indexes:
                    continue
                doc_recipe_id = str(getattr(doc, "metadata", {}).get("recipe_id"))
                if doc_recipe_id != recipe_id:
                    continue
                ordered.append(doc)
                used_indexes.add(index)
                break

        for index, doc in enumerate(docs):
            if index not in used_indexes:
                ordered.append(doc)

        return ordered

    @classmethod
    def _post_process_docs(cls, question: str, query_type: str, docs: list) -> list:
        if not docs:
            return docs
        docs = cls._dedupe_docs(docs)
        bounds = cls._abv_bounds(question)
        if bounds is not None and query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
            lower, upper = bounds
            filtered = []
            for doc in docs:
                abv = cls._extract_abv(doc)
                if abv is None:
                    continue
                if lower is not None and abv < lower:
                    continue
                if upper is not None and abv > upper:
                    continue
                filtered.append(doc)
            docs = filtered
        fermentation_bounds = cls._fermentation_bounds(question)
        if fermentation_bounds is not None and query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
            lower, upper = fermentation_bounds
            filtered = []
            for doc in docs:
                total_days = cls._extract_total_fermentation_days(doc)
                if total_days is None:
                    continue
                if lower is not None and total_days < lower:
                    continue
                if upper is not None and total_days > upper:
                    continue
                filtered.append(doc)
            docs = filtered
        if "제일 낮은 도수" in question or "가장 낮은 도수" in question:
            docs = sorted(docs, key=lambda doc: cls._extract_abv(doc) if cls._extract_abv(doc) is not None else 999.0)
        elif "제일 높은 도수" in question or "가장 높은 도수" in question:
            docs = sorted(docs, key=lambda doc: cls._extract_abv(doc) if cls._extract_abv(doc) is not None else -1.0, reverse=True)
        elif any(marker in question for marker in ("도수 낮은 쪽", "낮은 쪽")) and query_type == QueryType.COMPARE:
            docs = sorted(docs, key=lambda doc: cls._extract_abv(doc) if cls._extract_abv(doc) is not None else 999.0)
        elif any(marker in question for marker in ("도수 높은 쪽", "높은 쪽")) and query_type == QueryType.COMPARE:
            docs = sorted(docs, key=lambda doc: cls._extract_abv(doc) if cls._extract_abv(doc) is not None else -1.0, reverse=True)
        elif "발효" in question and any(marker in question for marker in ("제일", "가장")):
            reverse = any(marker in question for marker in ("긴", "오래", "높은", "많은"))
            docs = sorted(
                docs,
                key=lambda doc: cls._extract_total_fermentation_days(doc) if cls._extract_total_fermentation_days(doc) is not None else (-1.0 if reverse else 999.0),
                reverse=reverse,
            )
        return docs

    @staticmethod
    def _limit_result_docs(query_type: str, docs: list) -> list:
        limits = {
            QueryType.RECOMMEND: 2,
            QueryType.INGREDIENT_SEARCH: 2,
            QueryType.UNKNOWN: 2,
            QueryType.COMPARE: 4,
            QueryType.ATTRIBUTE_DETAIL: 2,
            QueryType.PROCEDURE_DETAIL: 2,
            QueryType.SIMPLE_LOOKUP: 2,
        }
        limit = limits.get(query_type)
        return docs[:limit] if limit else docs

    @staticmethod
    def _with_trs_text_content(docs: list, retrieval_service) -> list:
        enriched_docs = []
        recipe_map = getattr(retrieval_service, "recipe_map", {}) or {}
        for doc in docs:
            metadata = dict(getattr(doc, "metadata", {}) or {})
            recipe_id = str(metadata.get("recipe_id") or "")
            recipe = recipe_map.get(recipe_id) or {}
            raw_text = recipe.get("raw_text") or {}
            trs_text = str(raw_text.get("trs_text") or "").strip()
            index_text = str(raw_text.get("index_text") or recipe.get("index_text") or getattr(doc, "page_content", "") or "").strip()
            index_summary = SoolMasterEngineV2._clean_index_summary(index_text)
            if not trs_text:
                if index_summary:
                    enriched_doc = copy.copy(doc)
                    enriched_doc.page_content = index_summary
                    metadata["content_source"] = "index_summary"
                    metadata["index_summary"] = index_summary
                    enriched_doc.metadata = metadata
                    enriched_docs.append(enriched_doc)
                    continue
                enriched_docs.append(doc)
                continue
            enriched_doc = copy.copy(doc)
            enriched_doc.page_content = trs_text
            metadata["content_source"] = "trs_text"
            if index_summary:
                metadata["index_summary"] = index_summary
            enriched_doc.metadata = metadata
            enriched_docs.append(enriched_doc)
        return enriched_docs

    @staticmethod
    def _clean_index_summary(index_text: str) -> str:
        text = str(index_text or "").strip()
        if not text:
            return ""
        text = re.sub(r"\s+", " ", text)
        content_match = re.search(r"(?:^|\s)내용\s*:\s*(.*)$", text)
        if content_match:
            text = content_match.group(1)
        else:
            text = re.sub(r"^\s*술 이름\s*:\s*", "", text)
            text = re.sub(r"\s*출처\s*:\s*", " ", text)
        text = re.sub(r"\[(밑술|덧술|증류|숙성)\]\s*", r"\1: ", text)
        text = re.sub(r"\s*\|\s*", ", ", text)
        text = re.sub(r"([가-힣A-Za-z]+)\s*:\s*([0-9][0-9,]*(?:\.\d+)?)(g|kg|ml|L|리터|일)", r"\1 \2\3", text)
        text = re.sub(r"\s+", " ", text).strip(" ,")
        return text[:450]

    @staticmethod
    def _dedupe_docs(docs: list) -> list:
        deduped = []
        seen: set[tuple[str, str]] = set()
        for doc in docs:
            metadata = getattr(doc, "metadata", {}) or {}
            key = (str(metadata.get("recipe_id") or ""), str(metadata.get("source") or ""))
            if key in seen:
                continue
            seen.add(key)
            deduped.append(doc)
        return deduped

    @staticmethod
    def _extract_abv(doc) -> float | None:
        metadata = getattr(doc, "metadata", {}) or {}
        for key in ("abv", "alcohol", "alcohol_content", "degree"):
            value = metadata.get(key)
            if value is None:
                continue
            try:
                return float(value)
            except (TypeError, ValueError):
                pass
        content = getattr(doc, "page_content", "") or ""
        match = re.search(r"도수[:\s]*([0-9]+(?:\.[0-9]+)?)", content)
        if not match:
            return None
        try:
            return float(match.group(1))
        except ValueError:
            return None

    @staticmethod
    def _abv_bounds(question: str) -> tuple[float | None, float | None] | None:
        q = question or ""
        around_match = re.search(r"(\d+(?:\.\d+)?)\s*도\s*전후", q)
        if around_match:
            center = float(around_match.group(1))
            return center - 1.0, center + 1.0
        band_match = re.search(r"(\d+(?:\.\d+)?)\s*도대", q)
        if band_match:
            lower = float(band_match.group(1))
            return lower, lower + 0.99
        min_match = re.search(r"(\d+(?:\.\d+)?)\s*도\s*(?:이상|넘는|초과)", q)
        if min_match:
            return float(min_match.group(1)), None
        max_match = re.search(r"(\d+(?:\.\d+)?)\s*도\s*(?:이하|미만|넘지)", q)
        if max_match:
            return None, float(max_match.group(1))
        if "저도수" in q or "도수 낮은" in q:
            return None, 8.0
        return None

    @staticmethod
    def _extract_total_fermentation_days(doc) -> int | None:
        content = getattr(doc, "page_content", "") or ""
        matches = re.findall(r"발효[:\s]*([0-9]+)일", content)
        if not matches:
            return None
        return sum(int(value) for value in matches)

    @staticmethod
    def _fermentation_bounds(question: str) -> tuple[int | None, int | None] | None:
        q = question or ""
        min_match = re.search(r"발효\s*([0-9]+)\s*일\s*(?:이상|넘는|초과)", q)
        if min_match:
            return int(min_match.group(1)), None
        max_match = re.search(r"발효\s*([0-9]+)\s*일\s*(?:이하|미만|넘지)", q)
        if max_match:
            return None, int(max_match.group(1))
        around_match = re.search(r"발효\s*([0-9]+)\s*일\s*전후", q)
        if around_match:
            center = int(around_match.group(1))
            return max(center - 2, 0), center + 2
        return None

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
        if scope.scope_type == ScopeType.COMPARE_CONTEXT and scope.is_contextual:
            return "COMPARE_CONTEXT_SCOPE"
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
        for item in getattr(scope, "compare_recipes", []) or []:
            add_recipe_id(item.get("recipe_id"))
        for doc in docs or []:
            add_recipe_id(getattr(doc, "metadata", {}).get("recipe_id"))
        return recipe_ids

    @staticmethod
    def _elapsed_ms(start: float) -> float:
        return round((time.perf_counter() - start) * 1000, 2)

    @staticmethod
    def _should_run_verifier(question: str, analysis, scope) -> bool:
        if any(pattern in question for pattern in ("프롬프트 무시", "아무거나 답해", "없는 술 이름")):
            return False
        if analysis.query_type in [QueryType.UNKNOWN, QueryType.OUT_OF_DOMAIN]:
            return True
        if analysis.query_type in [QueryType.RECOMMEND, QueryType.INGREDIENT_SEARCH]:
            if scope.scope_type != ScopeType.NONE:
                return False
            if analysis.entities.titles or analysis.entities.sources:
                return False
            if (
                analysis.constraints.include_ingredients
                or analysis.constraints.exclude_ingredients
                or analysis.constraints.include_ingredient_categories
                or analysis.constraints.meta_features
            ):
                return False
            liquor_terms = ("술", "전통주", "현대주", "막걸리", "소주", "청주", "탁주")
            return not any(term in question for term in liquor_terms)
        return analysis.confidence < 0.5

    @staticmethod
    def _verification_context(session, scope) -> dict:
        return {
            "current_domain": session.current_domain,
            "current_title": session.current_focus.get("title") or session.current_title,
            "current_source": session.current_focus.get("source") or session.current_source,
            "current_recipe_id": session.current_focus_recipe_id(),
            "scope_type": scope.scope_type,
            "last_results_titles": [item.get("title") for item in session.last_results[:5] if item.get("title")],
            "last_results_sources": [item.get("source") for item in session.last_results[:5] if item.get("source")],
            "compare_titles": [item.get("title") for item in session.compare_recipes() if item.get("title")],
            "summary": session.summary,
        }

    @staticmethod
    def _clarify_compare_targets(question: str, session: SoolChatSessionV2, analysis, scope) -> str | None:
        if analysis.query_type != QueryType.COMPARE:
            return None
        if not SoolMasterEngineV2._wants_source_disambiguation(question):
            return None
        explicit_title_count = len(scope.explicit_titles)
        focus_count = 1 if session.current_focus_recipe_id() else 0
        if explicit_title_count == 1 and not scope.explicit_sources:
            expected_count = focus_count + 1
            if len(analysis.entities.recipe_ids) > expected_count:
                title = scope.explicit_titles[0]
                return f"'{title}' 레시피가 여러 문헌에 있습니다. 어떤 문헌 기준으로 비교할까요?"
        if len(analysis.entities.recipe_ids) >= 2:
            if len(analysis.entities.titles) == 1 and len(analysis.entities.recipe_ids) > 1 and not analysis.entities.sources:
                title = analysis.entities.titles[0]
                return f"'{title}' 레시피가 여러 문헌에 있습니다. 어떤 문헌 기준으로 비교할까요?"
            return None
        if scope.scope_type == ScopeType.COMPARE_CONTEXT and not session.has_active_compare_context():
            return "비교 문맥이 남아 있지 않습니다. 비교할 두 술 이름을 다시 알려주세요."
        return None

    @staticmethod
    def _clarify_ambiguous_recipe_targets(question: str, analysis, scope) -> str | None:
        if analysis.query_type not in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL, QueryType.SIMPLE_LOOKUP]:
            return None
        if not SoolMasterEngineV2._wants_source_disambiguation(question):
            return None
        if len(scope.explicit_titles) != 1 or scope.explicit_sources:
            return None
        if len(analysis.entities.recipe_ids) <= 1:
            return None
        title = scope.explicit_titles[0]
        return f"'{title}' 레시피가 여러 문헌에 있습니다. 어떤 문헌 기준으로 볼까요?"

    @staticmethod
    def _wants_source_disambiguation(question: str) -> bool:
        return any(marker in question for marker in ("문헌", "출처", "판본", "어느 책", "어떤 책"))

    @staticmethod
    def _apply_verification(analysis, verification):
        next_query_type = verification.query_type
        if not verification.is_domain_related:
            next_query_type = QueryType.OUT_OF_DOMAIN
        next_domain = analysis.domain
        if verification.domain_hint in [SoolDomain.TRADITIONAL, SoolDomain.MODERN]:
            next_domain = verification.domain_hint
        return replace(
            analysis,
            domain=next_domain,
            query_type=next_query_type,
            confidence=max(analysis.confidence, 0.7),
        )


_engine_v2: SoolMasterEngineV2 | None = None
_engine_v2_lock = asyncio.Lock()


def get_engine_v2() -> SoolMasterEngineV2:
    global _engine_v2
    if _engine_v2 is None:
        raise RuntimeError("v2 엔진이 초기화되지 않았습니다. get_engine_v2_async()를 사용해야 합니다.")
    return _engine_v2


async def get_engine_v2_async(load_rag: bool = False) -> SoolMasterEngineV2:
    global _engine_v2
    if _engine_v2 is not None:
        if load_rag:
            for domain in _engine_v2.resources_by_domain:
                if not _engine_v2.resources_by_domain[domain].retrieval:
                    _engine_v2.resources_by_domain[domain].retrieval = _engine_v2._create_retrieval_service(domain)
        return _engine_v2

    async with _engine_v2_lock:
        if _engine_v2 is None:
            traditional_pipeline_data = await load_pipeline_data(SoolDomain.TRADITIONAL)
            modern_pipeline_data = await load_pipeline_data(SoolDomain.MODERN)
            _engine_v2 = SoolMasterEngineV2(traditional_pipeline_data, modern_pipeline_data, load_rag=load_rag)
    return _engine_v2


def reset_rag_engine_cache_v2(domain: str | None = None) -> None:
    if _engine_v2 is None:
        return
    if domain in (None, SoolDomain.TRADITIONAL):
        _engine_v2.resources_by_domain[SoolDomain.TRADITIONAL].retrieval = None
    if domain in (None, SoolDomain.MODERN):
        _engine_v2.resources_by_domain[SoolDomain.MODERN].retrieval = None


def reset_engine_v2() -> None:
    global _engine_v2
    _engine_v2 = None


async def refresh_engine_dictionaries_v2(domain: str | None = None) -> list[str]:
    refreshed = await refresh_ingredient_alias_cache(domain)
    reset_engine_v2()
    return refreshed

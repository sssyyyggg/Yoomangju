"""실서비스와 디버그 API에서 쓰는 전체 파이프라인 실행기."""

import asyncio
import copy
import logging
import time
from dataclasses import dataclass

from app.ai.sool_pipeline.context_resolver import ContextResolver
from app.ai.sool_pipeline.data_repository import PipelineData, load_pipeline_data, recipe_collection_name
from app.ai.sool_pipeline.direct_lookup import DirectLookupService
from app.ai.sool_pipeline.domain_router import has_explicit_modern_keyword, strip_domain_keyword, has_explicit_traditional_keyword
from app.ai.sool_pipeline.index_manager import ensure_indices
from app.ai.sool_pipeline.intent_router import SoolRouter
from app.ai.sool_pipeline.llm import generate_answer
from app.ai.sool_pipeline.rag_engine import RAGEngine
from app.ai.sool_pipeline.response_formatter import ResponseFormatter
from app.ai.sool_pipeline.semantic_router import SemanticRouter
from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.session_updater import (
    followup_reason,
    reference_recipe_ids,
    update_current_from_context,
    update_current_from_docs,
    update_current_from_recipe,
    update_last_results_from_docs,
)
from app.ai.sool_pipeline.template_answer import TemplateAnswerService
from app.ai.sool_pipeline.types import (
    AnswerResult,
    ContextResolution,
    ContextType,
    PipelineResult,
    RouteResult,
    SoolDomain,
    SoolIntent,
)
from app.core.config import settings


log = logging.getLogger("uvicorn.error")


@dataclass
class DomainResources:
    pipeline_data: PipelineData
    raw_data: list[dict]
    recipe_titles: list[str]
    sources: list[str]
    router: SoolRouter
    direct_lookup: DirectLookupService
    context_resolver: ContextResolver
    ids_by_title: dict[str, set[str]]
    ids_by_source: dict[str, set[str]]
    semantic_router: SemanticRouter
    rag_engine: RAGEngine | None = None


class SoolMasterEngine:
    """질문 라우팅, 검색, 답변 생성을 순서대로 실행함."""

    def __init__(
        self,
        traditional_pipeline_data: PipelineData,
        modern_pipeline_data: PipelineData,
        load_semantic: bool = False,
        load_rag: bool = False,
    ):
        """원본 데이터와 파이프라인 구성요소 초기화함."""
        self.formatter = ResponseFormatter()
        self.template_service = TemplateAnswerService(self.formatter)

        self.resources_by_domain = {
            SoolDomain.TRADITIONAL: self._build_resources(SoolDomain.TRADITIONAL, traditional_pipeline_data),
            SoolDomain.MODERN: self._build_resources(SoolDomain.MODERN, modern_pipeline_data),
        }
        if load_rag:
            for domain in self.resources_by_domain:
                self.resources_by_domain[domain].rag_engine = self._create_rag_engine(domain)

    def _build_resources(self, domain: str, pipeline_data: PipelineData) -> DomainResources:
        raw_data = pipeline_data.recipes
        recipe_titles = sorted({
            item.get("title", "")
            for item in raw_data
            if item.get("title")
        })
        sources = pipeline_data.sources or sorted({
            item.get("source") or item.get("book_name")
            for item in raw_data
            if item.get("source") or item.get("book_name")
        })
        ids_by_title: dict[str, set[str]] = {}
        ids_by_source: dict[str, set[str]] = {}
        for item in raw_data:
            recipe_id = item.get("recipe_id")
            if not recipe_id:
                continue
            title = item.get("title")
            source = item.get("source") or item.get("book_name")
            if title:
                ids_by_title.setdefault(title, set()).add(recipe_id)
            if source:
                ids_by_source.setdefault(source, set()).add(recipe_id)

        semantic_router = SemanticRouter(domain=domain)

        return DomainResources(
            pipeline_data=pipeline_data,
            raw_data=raw_data,
            recipe_titles=recipe_titles,
            sources=sources,
            router=SoolRouter(
                recipe_titles=recipe_titles,
                sources=sources,
                semantic_router=semantic_router,
            ),
            direct_lookup=DirectLookupService(raw_data),
            context_resolver=ContextResolver(raw_data, recipe_titles, sources, domain=domain),
            ids_by_title=ids_by_title,
            ids_by_source=ids_by_source,
            semantic_router=semantic_router,
        )

    def _get_resources(self, domain: str) -> DomainResources:
        return self.resources_by_domain.get(domain, self.resources_by_domain[SoolDomain.TRADITIONAL])

    def get_context_resolver(self, domain: str) -> ContextResolver:
        return self._get_resources(domain).context_resolver

    def resolve_domain(
        self,
        question: str,
        session: SoolChatSession | None = None,
    ) -> str:
        """'현대' 키워드가 있거나 현대주 관련 연계 질문일 때만 현대주로 판별함."""

        # 1. 명시적 현대주 키워드 확인 (우선순위 높음)
        if has_explicit_modern_keyword(question):
            return SoolDomain.MODERN

        # 2. 명시적 전통주 키워드 확인 (현대주 문맥 이탈용)
        if has_explicit_traditional_keyword(question):
            return SoolDomain.TRADITIONAL

        # 3. 명시적 키워드가 없을 때, 기존 맥락이 현대주인 경우의 유지 로직
        if session and session.current_domain == SoolDomain.MODERN:
            # 선택 대기 중이면 무조건 유지
            if session.last_action == "WAITING_FOR_SELECTION":
                return SoolDomain.MODERN

            scoped_session = self._scoped_session(session, SoolDomain.MODERN)
            context = self.get_context_resolver(SoolDomain.MODERN).resolve_context(
                question,
                scoped_session,
            )
            
            # 연계 질문(Contextual)이거나, 혹은 전통주 전용 술 이름이 질문에 포함되지 않았다면 현대주 유지
            # (현대주 대화 도중에 뜬금없이 고대로 넘어가는 것을 방지)
            if context.is_contextual:
                return SoolDomain.MODERN
            
            # 전통주 도메인 전용 술 이름이 있는지 확인
            traditional_titles = self.get_context_resolver(SoolDomain.TRADITIONAL).find_titles_in_question(question)
            if not traditional_titles:
                return SoolDomain.MODERN

        # 4. 그 외 모든 경우(새로운 전통주 질문 등)는 전통주로 분류
        return SoolDomain.TRADITIONAL

    def _detect_entity_domains(self, question: str) -> set[str]:
        matched_domains: set[str] = set()
        for domain, resources in self.resources_by_domain.items():
            if resources.context_resolver.find_titles_in_question(question):
                matched_domains.add(domain)
                continue
            if resources.context_resolver.find_sources_in_question(question):
                matched_domains.add(domain)
        return matched_domains

    def scope_session(self, session: SoolChatSession, domain: str) -> SoolChatSession:
        """도메인 판정용으로 세션 상태를 현재 도메인 범위로 제한한 복사본 반환함."""
        return self._scoped_session(session, domain)

    def _scoped_session(self, session: SoolChatSession, domain: str) -> SoolChatSession:
        """다른 도메인 상태가 현재 질문 판정에 섞이지 않도록 세션을 도메인 범위로 제한함."""
        scoped = SoolChatSession.from_dict(copy.deepcopy(session.to_dict()))

        if scoped.current_domain != domain:
            scoped.pending_results = []
            scoped.current_recipe_id = None
            scoped.current_title = None
            scoped.current_source = None
            scoped.current_intent = None
            scoped.last_query = None
            scoped.last_results = []
            scoped.current_filters = scoped._default_filters()
            scoped.summary = None
            return scoped

        scoped.last_results = [
            item for item in scoped.last_results
            if item.get("domain") in [None, domain]
        ]
        return scoped

    def _create_rag_engine(self, domain: str) -> RAGEngine:
        ensure_indices(domain)
        resources = self._get_resources(domain)
        if domain == SoolDomain.MODERN:
            return RAGEngine(
                recipes=resources.raw_data,
                ingredients=resources.pipeline_data.ingredients,
                faiss_index_dir=settings.modern_faiss_index_dir,
                faiss_index_name=settings.modern_faiss_index_name,
                bm25_pkl_path=settings.modern_bm25_pkl_path,
                domain=SoolDomain.MODERN,
            )
        return RAGEngine(
            recipes=resources.raw_data,
            ingredients=resources.pipeline_data.ingredients,
            domain=SoolDomain.TRADITIONAL,
        )

    def _get_rag_engine(self, domain: str) -> RAGEngine:
        resources = self._get_resources(domain)
        if not resources.rag_engine:
            resources.rag_engine = self._create_rag_engine(domain)
        return resources.rag_engine

    def rule_route(
        self,
        question: str,
        session: SoolChatSession | None = None,
        domain: str | None = None,
    ) -> RouteResult:
        """룰 기반 라우팅만 실행함."""
        target_domain = domain or self.resolve_domain(question, session)
        resources = self._get_resources(target_domain)
        return resources.router.route(question, session=session, use_semantic=False)

    def semantic_route(
        self,
        question: str,
        session: SoolChatSession | None = None,
        domain: str | None = None,
    ) -> RouteResult:
        """시멘틱 라우팅만 실행함."""
        target_domain = domain or self.resolve_domain(question, session)
        resources = self._get_resources(target_domain)
        return resources.semantic_router.route(question)

    def route(
        self,
        question: str,
        session: SoolChatSession | None = None,
        domain: str | None = None,
    ) -> RouteResult:
        """룰 라우터 후 필요하면 시멘틱 라우터까지 실행함."""
        target_domain = domain or self.resolve_domain(question, session)
        resources = self._get_resources(target_domain)
        return resources.router.route(question, session=session, use_semantic=True)

    def retrieve(
        self,
        question: str,
        route: RouteResult | None = None,
        session: SoolChatSession | None = None,
        context: "ContextResolution | None" = None,
        domain: str = SoolDomain.TRADITIONAL,
    ) -> tuple[str, list]:
        """질문을 검색용 query로 정리하고 RAG 검색 실행함."""
        rag_engine = self._get_rag_engine(domain)
        resources = self._get_resources(domain)
        intent = route.intent if route else SoolIntent.UNKNOWN

        target_recipe_ids = set()
        if context:
            if context.target_recipe_id:
                target_recipe_ids.add(context.target_recipe_id)
            if context.context_type == ContextType.RESULT_LIST and context.last_results:
                for res in context.last_results:
                    rid = res.get("recipe_id")
                    if rid:
                        target_recipe_ids.add(rid)

        found_titles = route.found_titles if route else None
        found_sources = route.found_sources if route else None

        # 역인덱스 O(1) 조회로 title/source → recipe_id 매핑
        if found_titles and found_sources:
            title_ids = set()
            for t in found_titles:
                title_ids |= resources.ids_by_title.get(t, set())
            source_ids = set()
            for s in found_sources:
                source_ids |= resources.ids_by_source.get(s, set())
            target_recipe_ids |= title_ids & source_ids
        elif found_titles:
            for t in found_titles:
                target_recipe_ids |= resources.ids_by_title.get(t, set())
        elif found_sources:
            for s in found_sources:
                target_recipe_ids |= resources.ids_by_source.get(s, set())

        # 아무 조건도 없었다면 None, 조건이 있었는데 매칭 없다면 빈 리스트
        target_ids_list = list(target_recipe_ids) if (target_recipe_ids or found_titles or found_sources or (context and context.target_recipe_id)) else None

        docs = rag_engine.retrieve_and_rerank(
            question,
            intent=intent,
            target_recipe_ids=target_ids_list,
            is_expansion=context.is_expansion if context else False,
        )
        return question, docs

    def answer_from_docs(
        self,
        question: str,
        route: RouteResult,
        refined_query: str,
        docs: list,
        run_llm: bool = True,
        domain: str = SoolDomain.TRADITIONAL,
    ) -> AnswerResult:
        """검색 문서 기반으로 템플릿 또는 LLM 답변 생성함."""
        if not docs:
            return self.template_service.fallback_answer(docs, route.intent, domain=domain)

        template_answer = self.template_service.try_template_answer(refined_query, docs, route.intent, domain=domain)
        if template_answer:
            return template_answer

        if not run_llm or not self.template_service.should_call_llm(route.intent, refined_query, docs):
            return self.template_service.fallback_answer(docs, route.intent, domain=domain)

        rag_engine = self._get_rag_engine(domain)
        context = rag_engine.build_context(docs, intent=route.intent)
        llm_result = generate_answer(refined_query, context, intent=route.intent, domain=domain)
        return AnswerResult(
            answer=llm_result.answer,
            answer_type="llm",
            llm_called=True,
            token_usage=llm_result.token_usage,
            evidence=self.formatter.evidence(docs),
            context=context,
        )

    def handle_request(
        self,
        session: SoolChatSession,
        question: str,
        run_llm: bool = True,
    ) -> PipelineResult:
        """실서비스 질문 1건 전체 처리함."""
        timings = {}
        total_start = time.perf_counter()

        domain = self.resolve_domain(question, session)
        resources = self._get_resources(domain)
        scoped_session = self._scoped_session(session, domain)
        context = resources.context_resolver.resolve_context(question, scoped_session)
        log.info("Dataset domain resolved: domain=%s question=%s", domain, question)
        if context.context_type == ContextType.SELECTION:
            recipe, message = resources.direct_lookup.handle_selection(session, question)
            answer = message or self.formatter.direct_recipe(recipe)
            timings["total_ms"] = self._elapsed_ms(total_start)
            if recipe:
                update_current_from_recipe(
                    session,
                    recipe,
                    SoolIntent.SIMPLE_LOOKUP,
                    question,
                    domain=domain,
                )
            session.update(question, answer)
            return PipelineResult(question, answer, RouteResult(SoolIntent.SIMPLE_LOOKUP, 1.0), False, "direct_lookup", timings=timings)

        routing_question = context.route_question or question

        t0 = time.perf_counter()
        route = self.route(routing_question, session=scoped_session, domain=domain)
        route = resources.context_resolver.adjust_context_route(question, route, context)
        route = resources.context_resolver.merge_context_matches(route, context)
        timings["route_ms"] = self._elapsed_ms(t0)

        # [최적화] 확신도가 너무 낮거나 의도가 불분명하면 RAG 검색 전 조기 종료
        if route.intent == SoolIntent.UNKNOWN and route.confidence < 0.3:
            answer = "관련 정보를 찾지 못했습니다."
            final_answer = f"{answer}\n\n---\n질문 분류: {route.intent} (confidence={route.confidence:.2f})"
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.update(question, final_answer)
            return PipelineResult(question, final_answer, route, False, "low_confidence", timings=timings)

        if route.intent == SoolIntent.GREETING:
            answer = self.formatter.greeting(domain=domain)
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.update(question, answer)
            return PipelineResult(question, answer, route, False, "greeting", timings=timings)

        # # [지름길] 레시피 상세 요청이고 이미 타겟이 명확하다면 RAG/LLM 없이 직접 조회
        # if route.intent == SoolIntent.RECIPE_DETAIL and context.target_recipe_id:
        #     recipe = resources.direct_lookup.recipes_by_id.get(str(context.target_recipe_id))
        #     if recipe:
        #         answer = self.formatter.direct_recipe(recipe) # 상세 정보용 포맷터 사용
        #         timings["total_ms"] = self._elapsed_ms(total_start)
        #         update_current_from_recipe(session, recipe, route.intent, question, domain=domain)
        #         session.update(question, answer)
        #         return PipelineResult(question, answer, route, False, "direct_lookup_detail", timings=timings)

        if route.intent == SoolIntent.HELP:
            answer = self.formatter.help(domain=domain)
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.update(question, answer)
            return PipelineResult(question, answer, route, False, "help", timings=timings)

        if route.intent == SoolIntent.OUT_OF_DOMAIN:
            answer = self.formatter.out_of_domain(domain=domain)
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.update(question, answer)
            return PipelineResult(question, answer, route, False, "out_of_domain", timings=timings)

        if route.intent == SoolIntent.SIMPLE_LOOKUP:
            recipe, message = resources.direct_lookup.lookup(
                session=session,
                title=route.target_title,
                source=route.found_sources,
            )
            if message:
                timings["total_ms"] = self._elapsed_ms(total_start)
                session.current_domain = domain
                session.update(question, message)
                return PipelineResult(question, message, route, False, "selection_required", timings=timings)
            if recipe:
                answer = self.formatter.direct_recipe(recipe)
                timings["total_ms"] = self._elapsed_ms(total_start)
                update_current_from_recipe(session, recipe, route.intent, question, domain=domain)
                session.update(question, answer)
                return PipelineResult(question, answer, route, False, "direct_lookup", timings=timings)

        search_question = strip_domain_keyword(context.search_question or routing_question, domain)

        t1 = time.perf_counter()
        refined_query, docs = self.retrieve(search_question, route, session=None, context=context, domain=domain)
        refined_query, docs = resources.context_resolver.realign_context_docs(
            refined_query=refined_query,
            docs=docs,
            route=route,
            context=context,
            retrieve=lambda q, r, s: self.retrieve(q, r, s, domain=domain),
        )
        timings["retrieve_ms"] = self._elapsed_ms(t1)

        t2 = time.perf_counter()
        answer_result = self.answer_from_docs(question, route, refined_query, docs, run_llm=run_llm, domain=domain)
        timings["answer_ms"] = self._elapsed_ms(t2)
        timings["total_ms"] = self._elapsed_ms(total_start)

        final_answer = answer_result.answer
        if answer_result.evidence:
            final_answer = f"{final_answer}\n\n---\n응답 방식: {answer_result.answer_type}\n{answer_result.evidence}"
        final_answer = f"{final_answer}\n\n---\n질문 분류: {route.intent} (confidence={route.confidence:.2f})"

        update_current_from_context(session, context, route.intent, refined_query, domain=domain)
        update_current_from_docs(session, docs, route.intent, refined_query, domain=domain, is_contextual=context.is_contextual)
        update_last_results_from_docs(session, docs, route.intent, refined_query, domain=domain, is_contextual=context.is_contextual)
        session.current_domain = domain
        session.update(question, final_answer)
        rag_engine = self._get_rag_engine(domain)
        retrieval = {
            "refined_query": refined_query,
            "is_followup": context.is_contextual,
            "domain": domain,
            "collection": recipe_collection_name(domain),
            "rag_used": True,
            "selected_index": settings.modern_faiss_index_name if domain == SoolDomain.MODERN else "index",
            "context_type": context.context_type,
            "followup_reason": followup_reason(context, session),
            "route_question": routing_question,
            "search_question": search_question,
            "reference_recipe_ids": reference_recipe_ids(context, docs),
            "target_recipe_id": context.target_recipe_id,
            "docs": rag_engine.docs_to_payload(docs),
        }
        return PipelineResult(
            question=question,
            answer=final_answer,
            route=route,
            llm_generated=answer_result.llm_called,
            answer_type=answer_result.answer_type,
            token_usage=answer_result.token_usage,
            timings=timings,
            retrieval=retrieval,
        )


    @staticmethod
    def _elapsed_ms(start: float):
        """elapsed milliseconds 계산함."""
        return round((time.perf_counter() - start) * 1000, 2)


_engine: SoolMasterEngine | None = None
_engine_lock = asyncio.Lock()


def get_engine() -> SoolMasterEngine:
    """싱글턴 엔진 반환함."""
    global _engine
    if _engine is None:
        raise RuntimeError("SoolMasterEngine is not initialized. Use get_engine_async().")
    return _engine


async def get_engine_async() -> SoolMasterEngine:
    """Load MongoDB pipeline data once and return the shared engine."""
    global _engine
    if _engine is not None:
        return _engine

    async with _engine_lock:
        if _engine is None:
            traditional_pipeline_data = await load_pipeline_data(SoolDomain.TRADITIONAL)
            modern_pipeline_data = await load_pipeline_data(SoolDomain.MODERN)
            _engine = SoolMasterEngine(traditional_pipeline_data, modern_pipeline_data)
    return _engine


def reset_rag_engine_cache(domain: str | None = None) -> None:
    """Drop loaded RAG engines so rebuilt index files are loaded on next request."""
    if _engine is None:
        return
    if domain in (None, SoolDomain.TRADITIONAL):
        _engine.resources_by_domain[SoolDomain.TRADITIONAL].rag_engine = None
    if domain in (None, SoolDomain.MODERN):
        _engine.resources_by_domain[SoolDomain.MODERN].rag_engine = None

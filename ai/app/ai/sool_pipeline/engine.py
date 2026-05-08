"""실서비스와 디버그 API에서 쓰는 전체 파이프라인 실행기."""

import asyncio
import json
import logging
import time

from app.ai.sool_pipeline.context_resolver import ContextResolver
from app.ai.sool_pipeline.data_repository import PipelineData, load_pipeline_data
from app.ai.sool_pipeline.direct_lookup import DirectLookupService
from app.ai.sool_pipeline.domain_router import resolve_domain, strip_domain_keyword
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


class SoolMasterEngine:
    """질문 라우팅, 검색, 답변 생성을 순서대로 실행함."""

    def __init__(self, pipeline_data: PipelineData, load_semantic: bool = False, load_rag: bool = False):
        """원본 데이터와 파이프라인 구성요소 초기화함."""
        self.pipeline_data = pipeline_data
        self.raw_data = pipeline_data.recipes
        self.recipe_map = {
            item.get("recipe_id"): item
            for item in self.raw_data
            if item.get("recipe_id")
        }

        self.recipe_titles = sorted({
            item.get("title", "")
            for item in self.raw_data
            if item.get("title")
        })
        self.sources = pipeline_data.sources or sorted({
            item.get("source") or item.get("book_name")
            for item in self.raw_data
            if item.get("source") or item.get("book_name")
        })

        self.semantic_router = SemanticRouter() if load_semantic else None
        self.router = SoolRouter(
            recipe_titles=self.recipe_titles,
            sources=self.sources,
            semantic_router=self.semantic_router,
        )
        self.direct_lookup = DirectLookupService(self.raw_data)
        self.rag_engine = self._create_rag_engine() if load_rag else None
        self.modern_raw_data: list[dict] | None = None
        self.modern_rag_engine: RAGEngine | None = None
        self.context_resolver = ContextResolver(self.raw_data, self.recipe_titles, self.sources)
        self.formatter = ResponseFormatter()
        self.template_service = TemplateAnswerService(self.formatter)

        # title/source → recipe_id 역인덱스. retrieve() 시 O(n) raw_data 순회 제거용.
        self._ids_by_title: dict[str, set[str]] = {}
        self._ids_by_source: dict[str, set[str]] = {}
        for item in self.raw_data:
            r_id = item.get("recipe_id")
            if not r_id:
                continue
            title = item.get("title")
            source = item.get("source") or item.get("book_name")
            if title:
                self._ids_by_title.setdefault(title, set()).add(r_id)
            if source:
                self._ids_by_source.setdefault(source, set()).add(r_id)

    def _create_rag_engine(self) -> RAGEngine:
        ensure_indices(SoolDomain.TRADITIONAL)
        return RAGEngine(
            recipes=self.raw_data,
            ingredients=self.pipeline_data.ingredients,
            domain=SoolDomain.TRADITIONAL,
        )

    def _load_modern_data(self) -> list[dict]:
        if self.modern_raw_data is not None:
            return self.modern_raw_data
        with open(settings.modern_dataset_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError(f"Modern dataset must be a list: {settings.modern_dataset_path}")
        self.modern_raw_data = data
        return self.modern_raw_data

    def _create_modern_rag_engine(self) -> RAGEngine:
        ensure_indices(SoolDomain.MODERN)
        recipes = self._load_modern_data()
        return RAGEngine(
            recipes=recipes,
            ingredients=self._modern_ingredients(recipes),
            faiss_index_dir=settings.modern_faiss_index_dir,
            faiss_index_name=settings.modern_faiss_index_name,
            bm25_pkl_path=settings.modern_bm25_pkl_path,
            domain=SoolDomain.MODERN,
        )

    def _get_rag_engine(self, domain: str) -> RAGEngine:
        if domain == SoolDomain.MODERN:
            if not self.modern_rag_engine:
                self.modern_rag_engine = self._create_modern_rag_engine()
            return self.modern_rag_engine
        if not self.rag_engine:
            self.rag_engine = self._create_rag_engine()
        return self.rag_engine

    @staticmethod
    def _modern_ingredients(recipes: list[dict]) -> list[str]:
        values: set[str] = set()
        for item in recipes:
            for ingredient in item.get("search_meta", {}).get("ingredients_flat", []):
                if ingredient:
                    values.add(ingredient)
        return sorted(values, key=len, reverse=True)

    def rule_route(self, question: str, session: SoolChatSession | None = None) -> RouteResult:
        """룰 기반 라우팅만 실행함."""
        return self.router.route(question, session=session, use_semantic=False)

    def semantic_route(self, question: str) -> RouteResult:
        """시멘틱 라우팅만 실행함."""
        if not self.semantic_router:
            self.semantic_router = SemanticRouter()
            self.router.semantic_router = self.semantic_router
        return self.semantic_router.route(question)

    def route(self, question: str, session: SoolChatSession | None = None) -> RouteResult:
        """룰 라우터 후 필요하면 시멘틱 라우터까지 실행함."""
        if not self.semantic_router:
            self.semantic_router = SemanticRouter()
            self.router.semantic_router = self.semantic_router
        return self.router.route(question, session=session, use_semantic=True)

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
        intent = route.intent if route else SoolIntent.UNKNOWN

        target_recipe_ids = set()
        if domain == SoolDomain.TRADITIONAL and context and context.target_recipe_id:
            target_recipe_ids.add(context.target_recipe_id)

        found_titles = route.found_titles if route and domain == SoolDomain.TRADITIONAL else None
        found_sources = route.found_sources if route and domain == SoolDomain.TRADITIONAL else None

        # 역인덱스 O(1) 조회로 title/source → recipe_id 매핑
        if found_titles and found_sources:
            title_ids = set()
            for t in found_titles:
                title_ids |= self._ids_by_title.get(t, set())
            source_ids = set()
            for s in found_sources:
                source_ids |= self._ids_by_source.get(s, set())
            target_recipe_ids |= title_ids & source_ids
        elif found_titles:
            for t in found_titles:
                target_recipe_ids |= self._ids_by_title.get(t, set())
        elif found_sources:
            for s in found_sources:
                target_recipe_ids |= self._ids_by_source.get(s, set())

        # 아무 조건도 없었다면 None, 조건이 있었는데 매칭 없다면 빈 리스트
        target_ids_list = list(target_recipe_ids) if (target_recipe_ids or found_titles or found_sources or (context and context.target_recipe_id)) else None

        docs = rag_engine.retrieve_and_rerank(
            question,
            intent=intent,
            target_recipe_ids=target_ids_list,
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
            return self.template_service.fallback_answer(docs, route.intent)

        template_answer = self.template_service.try_template_answer(refined_query, docs, route.intent)
        if template_answer:
            return template_answer

        if not run_llm or not self.template_service.should_call_llm(route.intent, refined_query, docs):
            return self.template_service.fallback_answer(docs, route.intent)

        rag_engine = self._get_rag_engine(domain)
        context = rag_engine.build_context(docs, intent=route.intent)
        llm_result = generate_answer(refined_query, context, intent=route.intent)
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

        context = self.context_resolver.resolve_context(question, session)
        domain = resolve_domain(question, session)
        log.info("Dataset domain resolved: domain=%s question=%s", domain, question)
        if context.context_type == ContextType.SELECTION:
            recipe, message = self.direct_lookup.handle_selection(session, question)
            answer = message or self.formatter.direct_recipe(recipe)
            timings["total_ms"] = self._elapsed_ms(total_start)
            if recipe:
                update_current_from_recipe(session, recipe, SoolIntent.SIMPLE_LOOKUP, question)
            session.update(question, answer)
            return PipelineResult(question, answer, RouteResult(SoolIntent.SIMPLE_LOOKUP, 1.0), False, "direct_lookup", timings=timings)

        routing_question = context.route_question or question

        t0 = time.perf_counter()
        route = self.route(routing_question, session=session)
        route = self.context_resolver.adjust_context_route(question, route, context)
        route = self.context_resolver.merge_context_matches(route, context)
        timings["route_ms"] = self._elapsed_ms(t0)

        if route.intent == SoolIntent.GREETING:
            answer = self.formatter.greeting()
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.update(question, answer)
            return PipelineResult(question, answer, route, False, "greeting", timings=timings)

        if route.intent == SoolIntent.HELP:
            answer = self.formatter.help()
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.update(question, answer)
            return PipelineResult(question, answer, route, False, "help", timings=timings)

        if route.intent == SoolIntent.OUT_OF_DOMAIN:
            answer = self.formatter.out_of_domain()
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.update(question, answer)
            return PipelineResult(question, answer, route, False, "out_of_domain", timings=timings)

        if route.intent == SoolIntent.SIMPLE_LOOKUP and domain != SoolDomain.MODERN:
            recipe, message = self.direct_lookup.lookup(
                session=session,
                title=route.target_title,
                source=route.found_sources,
            )
            if message:
                timings["total_ms"] = self._elapsed_ms(total_start)
                session.update(question, message)
                return PipelineResult(question, message, route, False, "selection_required", timings=timings)
            if recipe:
                answer = self.formatter.direct_recipe(recipe)
                timings["total_ms"] = self._elapsed_ms(total_start)
                self._update_current_from_recipe(session, recipe, route.intent, question)
                session.update(question, answer)
                return PipelineResult(question, answer, route, False, "direct_lookup", timings=timings)

        search_question = strip_domain_keyword(context.search_question or routing_question, domain)

        t1 = time.perf_counter()
        refined_query, docs = self.retrieve(search_question, route, session=None, context=context, domain=domain)
        refined_query, docs = self.context_resolver.realign_context_docs(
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

        update_current_from_context(session, context, route.intent, refined_query)
        update_current_from_docs(session, docs, route.intent, refined_query)
        update_last_results_from_docs(session, docs, route.intent, refined_query)
        session.current_domain = domain
        session.update(question, final_answer)
        rag_engine = self._get_rag_engine(domain)
        retrieval = {
            "refined_query": refined_query,
            "is_followup": context.is_contextual,
            "domain": domain,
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
            pipeline_data = await load_pipeline_data()
            _engine = SoolMasterEngine(pipeline_data)
    return _engine


def reset_rag_engine_cache(domain: str | None = None) -> None:
    """Drop loaded RAG engines so rebuilt index files are loaded on next request."""
    if _engine is None:
        return
    if domain in (None, SoolDomain.TRADITIONAL):
        _engine.rag_engine = None
    if domain in (None, SoolDomain.MODERN):
        _engine.modern_rag_engine = None

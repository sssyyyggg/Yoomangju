"""실서비스와 디버그 API에서 쓰는 전체 파이프라인 실행기."""

import asyncio
import time

from app.ai.sool_pipeline.context_resolver import ContextResolver
from app.ai.sool_pipeline.data_repository import PipelineData, load_pipeline_data
from app.ai.sool_pipeline.direct_lookup import DirectLookupService
from app.ai.sool_pipeline.intent_router import SoolRouter
from app.ai.sool_pipeline.llm import generate_answer
from app.ai.sool_pipeline.rag_engine import RAGEngine
from app.ai.sool_pipeline.response_formatter import ResponseFormatter
from app.ai.sool_pipeline.semantic_router import SemanticRouter
from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.template_answer import TemplateAnswerService
from app.ai.sool_pipeline.types import (
    AnswerResult,
    ContextResolution,
    ContextType,
    PipelineResult,
    RouteResult,
    SoolIntent,
)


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
        self.context_resolver = ContextResolver(self.raw_data, self.recipe_titles, self.sources)
        self.formatter = ResponseFormatter()
        self.template_service = TemplateAnswerService(self.formatter)

    def _create_rag_engine(self) -> RAGEngine:
        return RAGEngine(
            recipes=self.raw_data,
            ingredients=self.pipeline_data.ingredients,
        )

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
    ) -> tuple[str, list]:
        """질문을 검색용 query로 정리하고 RAG 검색 실행함."""
        if not self.rag_engine:
            self.rag_engine = self._create_rag_engine()
        intent = route.intent if route else SoolIntent.UNKNOWN
        
        target_recipe_ids = set()
        if context and context.target_recipe_id:
            target_recipe_ids.add(context.target_recipe_id)
            
        found_titles = route.found_titles if route else None
        found_sources = route.found_sources if route else None
        
        if found_titles or found_sources:
            for recipe in self.raw_data:
                r_id = recipe.get("recipe_id")
                if not r_id: continue
                
                r_title = recipe.get("title")
                r_source = recipe.get("source") or recipe.get("book_name")
                
                t_match = bool(found_titles) and (r_title in found_titles)
                s_match = bool(found_sources) and (r_source in found_sources)
                
                if found_titles and found_sources:
                    if t_match and s_match: target_recipe_ids.add(r_id)
                elif found_titles and t_match:
                    target_recipe_ids.add(r_id)
                elif found_sources and s_match:
                    target_recipe_ids.add(r_id)
                    
        # 아무 조건도 없었다면 None, 조건이 있었는데 매칭된 게 없다면 빈 리스트 전달
        target_ids_list = list(target_recipe_ids) if (target_recipe_ids or found_titles or found_sources or (context and context.target_recipe_id)) else None
        
        docs = self.rag_engine.retrieve_and_rerank(
            question,
            intent=intent,
            target_recipe_ids=target_ids_list,
        )
        return question, docs

    async def answer_from_docs(
        self,
        question: str,
        route: RouteResult,
        refined_query: str,
        docs: list,
        run_llm: bool = True,
    ) -> AnswerResult:
        """검색 문서 기반으로 템플릿 또는 LLM 답변 생성함."""
        if not docs:
            return self.template_service.fallback_answer(docs, route.intent)

        template_answer = self.template_service.try_template_answer(refined_query, docs, route.intent)
        if template_answer:
            return template_answer

        if not run_llm or not self.template_service.should_call_llm(route.intent, refined_query, docs):
            return self.template_service.fallback_answer(docs, route.intent)

        if not self.rag_engine:
            self.rag_engine = self._create_rag_engine()
        context = self.rag_engine.build_context(docs, intent=route.intent)
        llm_result = await generate_answer(refined_query, context, intent=route.intent)
        return AnswerResult(
            answer=llm_result.answer,
            answer_type="llm",
            llm_called=True,
            token_usage=llm_result.token_usage,
            evidence=self.formatter.evidence(docs),
            context=context,
        )

    async def handle_request(
        self,
        session: SoolChatSession,
        question: str,
        run_llm: bool = True,
    ) -> PipelineResult:
        """실서비스 질문 1건 전체 처리함."""
        timings = {}
        total_start = time.perf_counter()

        context = self.context_resolver.resolve_context(question, session)
        if context.context_type == ContextType.SELECTION:
            recipe, message = self.direct_lookup.handle_selection(session, question)
            answer = message or self.formatter.direct_recipe(recipe)
            timings["total_ms"] = self._elapsed_ms(total_start)
            if recipe:
                self._update_current_from_recipe(session, recipe, SoolIntent.SIMPLE_LOOKUP, question)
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

        if route.intent == SoolIntent.SIMPLE_LOOKUP:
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

        search_question = context.search_question or routing_question

        t1 = time.perf_counter()
        refined_query, docs = self.retrieve(search_question, route, session=None, context=context)
        refined_query, docs = self.context_resolver.realign_context_docs(
            refined_query=refined_query,
            docs=docs,
            route=route,
            context=context,
            retrieve=self.retrieve,
        )
        timings["retrieve_ms"] = self._elapsed_ms(t1)

        t2 = time.perf_counter()
        answer_result = await self.answer_from_docs(question, route, refined_query, docs, run_llm=run_llm)
        timings["answer_ms"] = self._elapsed_ms(t2)
        timings["total_ms"] = self._elapsed_ms(total_start)

        final_answer = answer_result.answer
        if answer_result.evidence:
            final_answer = f"{final_answer}\n\n---\n응답 방식: {answer_result.answer_type}\n{answer_result.evidence}"
        final_answer = f"{final_answer}\n\n---\n질문 분류: {route.intent} (confidence={route.confidence:.2f})"

        self._update_current_from_context(session, context, route.intent, refined_query)
        self._update_current_from_docs(session, docs, route.intent, refined_query)
        self._update_last_results_from_docs(session, docs, route.intent, refined_query)
        session.update(question, final_answer)
        retrieval = {
            "refined_query": refined_query,
            "is_followup": context.is_contextual,
            "context_type": context.context_type,
            "followup_reason": self._followup_reason(context, session),
            "route_question": routing_question,
            "search_question": search_question,
            "reference_recipe_ids": self._reference_recipe_ids(context, docs),
            "target_recipe_id": context.target_recipe_id,
            "docs": self.rag_engine.docs_to_payload(docs) if self.rag_engine else [],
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

    def _update_current_from_recipe(
        self,
        session: SoolChatSession,
        recipe: dict,
        intent: str,
        query: str,
    ):
        """직접 조회된 레시피로 현재 술 캐시 갱신함."""
        session.update_current(
            recipe_id=recipe.get("recipe_id"),
            title=recipe.get("title"),
            source=recipe.get("source") or recipe.get("book_name"),
            intent=intent,
            query=query,
        )

    @staticmethod
    def _followup_reason(context: ContextResolution, session: SoolChatSession) -> str:
        if context.context_type == ContextType.SELECTION:
            return "WAITING_FOR_SELECTION"
        if context.context_type == ContextType.RESULT_LIST and context.is_contextual:
            return "LAST_RESULTS_SCOPE"
        if context.context_type == ContextType.RECIPE and context.is_contextual and session.current_recipe_id:
            return "CURRENT_RECIPE_CONTEXT"
        if context.context_type == ContextType.RECIPE and not context.is_contextual and context.target_recipe_id:
            return "EXPLICIT_RECIPE_IN_QUESTION"
        return "NONE"

    @staticmethod
    def _reference_recipe_ids(context: ContextResolution, docs: list) -> list[str]:
        recipe_ids = []

        def add_recipe_id(value):
            if value is None:
                return
            recipe_id = str(value)
            if recipe_id and recipe_id not in recipe_ids:
                recipe_ids.append(recipe_id)

        add_recipe_id(context.target_recipe_id)
        for doc in docs or []:
            add_recipe_id(getattr(doc, "metadata", {}).get("recipe_id"))
        return recipe_ids

    def _update_current_from_context(
        self,
        session: SoolChatSession,
        context: ContextResolution,
        intent: str,
        query: str,
    ):
        """질문에 새 술이 명시된 경우 현재 recipe 기준을 먼저 교체함."""
        if context.context_type != ContextType.RECIPE:
            return
        if context.is_contextual:
            return
        if not context.target_recipe_id:
            return
        if intent in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH, SoolIntent.COMPARE]:
            return
        session.update_current(
            recipe_id=context.target_recipe_id,
            title=context.target_title,
            source=context.target_source,
            intent=intent,
            query=query,
        )

    def _update_current_from_docs(
        self,
        session: SoolChatSession,
        docs: list,
        intent: str,
        query: str,
    ):
        """RAG top 문서로 현재 술 캐시 갱신함. 추천 목록은 갱신 안 함."""
        if intent in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH, SoolIntent.COMPARE]:
            return
        if not docs:
            return

        metadata = getattr(docs[0], "metadata", {})
        session.update_current(
            recipe_id=metadata.get("recipe_id"),
            title=metadata.get("title"),
            source=metadata.get("source"),
            intent=intent,
            query=query,
        )

    def _update_last_results_from_docs(
        self,
        session: SoolChatSession,
        docs: list,
        intent: str,
        query: str,
    ):
        """추천/재료검색 결과 목록을 Redis 세션에 저장함."""
        if intent not in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH]:
            return
        if not docs:
            return
        results = []
        seen = set()
        for rank, doc in enumerate(docs[:8], 1):
            metadata = getattr(doc, "metadata", {})
            key = (metadata.get("recipe_id"), metadata.get("title"), metadata.get("source"))
            if key in seen:
                continue
            seen.add(key)
            results.append(
                {
                    "rank": rank,
                    "recipe_id": metadata.get("recipe_id"),
                    "title": metadata.get("title"),
                    "source": metadata.get("source"),
                    "content_preview": getattr(doc, "page_content", "")[:500],
                    "metadata": dict(metadata),
                }
            )
        session.update_last_results(results, intent, query)
        if results:
            titles = ", ".join(item.get("title") or "" for item in results[:3])
            session.summary = f"사용자는 {query} 질문으로 {titles} 등을 추천받았다."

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

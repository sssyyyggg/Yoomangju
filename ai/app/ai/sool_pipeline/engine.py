"""실서비스와 디버그 API에서 쓰는 전체 파이프라인 실행기."""

import asyncio
import re
import time

from app.ai.sool_pipeline.context_resolver import ContextResolver
from app.ai.sool_pipeline.data_repository import PipelineData, load_pipeline_data
from app.ai.sool_pipeline.direct_lookup import DirectLookupService
from app.ai.sool_pipeline.intent_router import SoolRouter
from app.ai.sool_pipeline.llm import generate_answer, rewrite_followup_question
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
    ) -> tuple[str, list]:
        """질문을 검색용 query로 정리하고 RAG 검색 실행함."""
        if not self.rag_engine:
            self.rag_engine = self._create_rag_engine()
        intent = route.intent if route else SoolIntent.UNKNOWN
        refined_query = self.rag_engine.rewrite_query(question, intent=intent, session=session)
        docs = self.rag_engine.retrieve_and_rerank(
            refined_query,
            intent=intent,
            found_titles=route.found_titles if route else None,
            found_sources=route.found_sources if route else None,
        )
        return refined_query, docs

    def answer_from_docs(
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
        refined_query, docs = self.retrieve(search_question, route, session=None)
        refined_query, docs = self.context_resolver.realign_context_docs(
            refined_query=refined_query,
            docs=docs,
            route=route,
            context=context,
            retrieve=self.retrieve,
        )
        timings["retrieve_ms"] = self._elapsed_ms(t1)

        t2 = time.perf_counter()
        answer_result = self.answer_from_docs(question, route, refined_query, docs, run_llm=run_llm)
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

    def _resolve_context(self, question: str, session: SoolChatSession) -> ContextResolution:
        """Redis 세션을 참고해 질문 문맥을 해석하되 intent는 바꾸지 않음."""
        explicit_titles = self._find_titles_in_question(question)
        explicit_sources = self._find_sources_in_question(question)
        has_current_ref = self._has_current_recipe_reference(question, session)

        if session.last_action == "WAITING_FOR_SELECTION" and self._looks_like_selection_input(question, session):
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.SELECTION,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        if has_current_ref and explicit_titles:
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.RECIPE,
                route_question=question,
                search_question=self._with_current_and_explicit_context(question, session, explicit_titles, explicit_sources),
                target_recipe_id=session.current_recipe_id,
                target_title=session.current_title,
                target_source=session.current_source,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        if explicit_titles:
            recipe = self._find_recipe_by_title(explicit_titles[0], explicit_sources)
            if recipe:
                return ContextResolution(
                    is_contextual=False,
                    context_type=ContextType.RECIPE,
                    route_question=question,
                    search_question=question,
                    target_recipe_id=recipe.get("recipe_id"),
                    target_title=recipe.get("title"),
                    target_source=recipe.get("source") or recipe.get("book_name"),
                    explicit_titles=explicit_titles,
                    explicit_sources=explicit_sources,
                )

        if self._looks_like_result_scope_question(question, session):
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.RESULT_LIST,
                route_question=question,
                search_question=self._with_last_results_context(question, session),
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                last_results=session.last_results,
            )

        if self._looks_like_recipe_context_question(question, session):
            route_question = self._rewrite_before_route(question, session, True)
            search_question = self._with_current_recipe_context(route_question, session)
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.RECIPE,
                route_question=route_question,
                search_question=search_question,
                target_recipe_id=session.current_recipe_id,
                target_title=session.current_title,
                target_source=session.current_source,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        return ContextResolution(route_question=question, search_question=question)

    def _adjust_context_route(
        self,
        question: str,
        route: RouteResult,
        context: ContextResolution,
    ) -> RouteResult:
        """문맥 플래그를 바탕으로 UNKNOWN이나 과거 FOLLOWUP 값을 실제 작업 intent로 보정함."""
        if route.intent == "FOLLOWUP":
            route = RouteResult(
                intent=SoolIntent.UNKNOWN,
                confidence=route.confidence,
                target_title=route.target_title,
                target_source=route.target_source,
                found_titles=route.found_titles,
                found_sources=route.found_sources,
            )
        if context.context_type == ContextType.NONE:
            return route

        if context.context_type == ContextType.RESULT_LIST:
            if route.intent in [SoolIntent.UNKNOWN, SoolIntent.SIMPLE_LOOKUP, SoolIntent.RECIPE_DETAIL]:
                return RouteResult(
                    intent=SoolIntent.RECOMMEND,
                    confidence=max(route.confidence, 0.75),
                    found_titles=route.found_titles,
                    found_sources=route.found_sources,
                )
            return route

        if context.context_type == ContextType.RECIPE and context.is_contextual:
            if route.intent in [
                SoolIntent.UNKNOWN,
                SoolIntent.SIMPLE_LOOKUP,
                SoolIntent.RECOMMEND,
                SoolIntent.INGREDIENT_SEARCH,
            ]:
                adjusted_intent = self._infer_followup_intent(question)
                return RouteResult(
                    intent=adjusted_intent,
                    confidence=max(route.confidence, 0.75),
                    target_title=route.target_title,
                    target_source=route.target_source,
                    found_titles=route.found_titles,
                    found_sources=route.found_sources,
                )
        return route

    def _merge_context_matches(self, route: RouteResult, context: ContextResolution) -> RouteResult:
        """문맥으로 확정한 술/문헌명을 RAG exact match 후보에 합침."""
        if context.context_type == ContextType.NONE:
            return route

        found_titles = list(route.found_titles or [])
        found_sources = list(route.found_sources or [])
        for title in [context.target_title, *context.explicit_titles]:
            if title and title not in found_titles:
                found_titles.append(title)
        for source in [context.target_source, *context.explicit_sources]:
            if source and source not in found_sources:
                found_sources.append(source)

        return RouteResult(
            intent=route.intent,
            confidence=route.confidence,
            target_title=route.target_title or context.target_title,
            target_source=route.target_source or context.target_source,
            found_titles=found_titles,
            found_sources=found_sources,
        )

    def _looks_like_selection_input(self, question: str, session: SoolChatSession) -> bool:
        """선택 대기 상태에서 번호나 문헌명이 들어왔는지 확인함."""
        q = question.strip()
        if re.fullmatch(r"\d+", q):
            return True
        for recipe in session.pending_results:
            source = recipe.get("source") or recipe.get("book_name")
            if source and source in q:
                return True
        return False

    def _looks_like_recipe_context_question(self, question: str, session: SoolChatSession) -> bool:
        """현재 술을 가리키는 연계질문인지 판단함."""
        if not session.current_recipe_id:
            return False
        if self._question_has_known_title(question):
            return False
        q = question.strip()
        recipe_markers = [
            "이 술", "그 술", "이 레시피", "그 레시피", "이건", "그건", "이거", "그거",
            "레시피", "발효", "기간", "재료", "비율", "맛", "도수", "과정", "출처",
        ]
        return any(marker in q for marker in recipe_markers) or len(q) <= 18

    def _has_current_recipe_reference(self, question: str, session: SoolChatSession) -> bool:
        """이 술/그 술 같은 표현이 현재 세션 술을 가리키는지 확인함."""
        if not session.current_recipe_id:
            return False
        q = question.strip()
        markers = [
            "이 술",
            "그 술",
            "이거",
            "그거",
            "얘",
            "이 레시피",
            "그 레시피",
            "이 술이랑",
            "그 술이랑",
        ]
        return any(marker in q for marker in markers)

    def _looks_like_result_scope_question(self, question: str, session: SoolChatSession) -> bool:
        """직전 결과 목록을 가리키는 연계질문인지 판단함."""
        if not session.last_results:
            return False
        if self._question_has_known_title(question):
            return False
        q = question.strip()
        result_markers = ["그중", "그 중", "거기서", "그 안에서", "그 목록", "위에", "추천한 것", "후보"]
        return any(marker in q for marker in result_markers)

    def _with_current_recipe_context(self, question: str, session: SoolChatSession) -> str:
        """현재 술 정보를 검색 query 앞에 붙임."""
        parts = []
        if session.current_source:
            parts.append(session.current_source)
        if session.current_title:
            parts.append(session.current_title)
        parts.append(question)
        return " ".join(part for part in parts if part)

    def _with_current_and_explicit_context(
        self,
        question: str,
        session: SoolChatSession,
        titles: list[str],
        sources: list[str],
    ) -> str:
        """현재 술과 질문에 나온 술을 함께 넣어 비교/대조 검색 질의를 만듦."""
        parts = []
        if session.current_source:
            parts.append(session.current_source)
        if session.current_title:
            parts.append(session.current_title)
        parts.extend(source for source in sources if source)
        parts.extend(title for title in titles if title)
        parts.append(question)
        return " ".join(part for part in parts if part)

    def _context_reference_titles(self, context: ContextResolution) -> list[str]:
        """디버깅용 참조 술 이름 목록을 만듦."""
        titles = []
        for title in [context.target_title, *context.explicit_titles]:
            if title and title not in titles:
                titles.append(title)
        return titles

    def _context_reference_sources(self, context: ContextResolution) -> list[str]:
        """디버깅용 참조 문헌 이름 목록을 만듦."""
        sources = []
        for source in [context.target_source, *context.explicit_sources]:
            if source and source not in sources:
                sources.append(source)
        return sources

    def _with_last_results_context(self, question: str, session: SoolChatSession) -> str:
        """직전 결과 목록 제목을 검색 query에 힌트로 붙임."""
        titles = [
            item.get("title")
            for item in session.last_results[:5]
            if item.get("title")
        ]
        return " ".join(titles + [question])

    def _find_titles_in_question(self, question: str) -> list[str]:
        """질문에 직접 등장한 술 제목을 찾음."""
        found = []
        for title in self.recipe_titles:
            base_title = re.sub(r"\(.*?\)", "", title).strip()
            if base_title and base_title in question and title not in found:
                found.append(title)
        return found

    def _find_sources_in_question(self, question: str) -> list[str]:
        """질문에 직접 등장한 문헌명을 찾음."""
        found = []
        for source in self.sources:
            base_source = re.sub(r"\(.*?\)", "", source).strip()
            if base_source and base_source in question and source not in found:
                found.append(source)
        return found

    def _find_recipe_by_title(self, title: str, sources: list[str] | None = None) -> dict | None:
        """제목과 문헌 조건으로 원본 recipe를 찾음."""
        matches = [item for item in self.raw_data if item.get("title") == title]
        if sources:
            source_set = set(sources)
            specific = [
                item for item in matches
                if (item.get("source") or item.get("book_name")) in source_set
            ]
            if specific:
                return specific[0]
        return matches[0] if matches else None

    def _rewrite_before_route(
        self,
        question: str,
        session: SoolChatSession,
        is_context_followup: bool,
    ) -> str:
        """연계질문이면 intent 분류 전에 독립 질문으로 재작성함."""
        if session.last_action == "WAITING_FOR_SELECTION":
            return question
        if not is_context_followup:
            return question

        try:
            rewritten = rewrite_followup_question(
                question,
                session.history,
                current_title=session.current_title,
                current_source=session.current_source,
                current_recipe_id=session.current_recipe_id,
            )
            return rewritten or question
        except Exception:
            return question

    def _realign_context_docs(
        self,
        refined_query: str,
        docs: list,
        route: RouteResult,
        context: ContextResolution,
    ) -> tuple[str, list]:
        """문맥 대상 recipe_id가 있으면 해당 문서를 우선함."""
        if context.context_type == ContextType.RESULT_LIST:
            result_ids = {item.get("recipe_id") for item in context.last_results if item.get("recipe_id")}
            if not result_ids:
                return refined_query, docs
            scoped_docs = [
                doc for doc in docs
                if getattr(doc, "metadata", {}).get("recipe_id") in result_ids
            ]
            other_docs = [
                doc for doc in docs
                if getattr(doc, "metadata", {}).get("recipe_id") not in result_ids
            ]
            return refined_query, scoped_docs + other_docs

        if context.context_type != ContextType.RECIPE or not context.target_recipe_id:
            return refined_query, docs

        reference_titles = set(self._context_reference_titles(context))
        same_recipe_docs = [
            doc for doc in docs
            if (
                getattr(doc, "metadata", {}).get("recipe_id") == context.target_recipe_id
                or getattr(doc, "metadata", {}).get("title") in reference_titles
            )
        ]
        if same_recipe_docs:
            other_docs = [
                doc for doc in docs
                if (
                    getattr(doc, "metadata", {}).get("recipe_id") != context.target_recipe_id
                    and getattr(doc, "metadata", {}).get("title") not in reference_titles
                )
            ]
            return refined_query, same_recipe_docs + other_docs

        if not context.search_question:
            return refined_query, docs

        retry_refined_query, retry_docs = self.retrieve(context.search_question, route, session=None)
        return retry_refined_query, retry_docs or docs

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

    def _question_has_known_title(self, question: str) -> bool:
        """질문에 새 술 제목이 직접 들어있는지 확인함."""
        for title in self.recipe_titles:
            base_title = re.sub(r"\(.*?\)", "", title).strip()
            if base_title and base_title in question:
                return True
        return False

    @staticmethod
    def _infer_followup_intent(question: str) -> str:
        """연계질문 문장 키워드로 보정 intent 결정함."""
        if any(word in question for word in ["차이", "비교", "다른 점", "공통점"]):
            return SoolIntent.COMPARE
        if any(word in question for word in ["추천", "어울려", "안주"]):
            return SoolIntent.RECOMMEND
        return SoolIntent.RECIPE_DETAIL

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

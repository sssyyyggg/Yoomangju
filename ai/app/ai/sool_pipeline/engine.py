"""실서비스와 디버그 API에서 쓰는 전체 파이프라인 실행기."""

import asyncio
import copy
import logging
import time
import re
from dataclasses import dataclass
import ahocorasick
from langchain_core.documents import Document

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
    automaton: ahocorasick.Automaton  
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

        # 도메인 리소스 빌드 시점에 단 1회 공용 오토마톤 선조립
        automaton = ahocorasick.Automaton()
        for t in recipe_titles:
            if t:
                clean_t = re.sub(r"\(.*?\)", "", str(t)).strip()
                if clean_t:  # 정제 후 빈 문자열이 아닐 때만 등록
                    automaton.add_word(clean_t, ("TITLE", t))
                    
        for s in sources:
            if s:
                clean_s = re.sub(r"\(.*?\)", "", str(s)).strip()
                if clean_s:
                    automaton.add_word(clean_s, ("SOURCE", s))
        automaton.make_automaton()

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

        import json
        mapping_data = {}
        mapping_path = settings.mapping_map_path()
        if mapping_path and mapping_path.exists():
            try:
                with open(mapping_path, "r", encoding="utf-8") as f:
                    mapping_data = json.load(f)
            except Exception:
                pass

        semantic_router = SemanticRouter(domain=domain)

        # 조립된 공용 오토마톤(automaton)을 Router와 ContextResolver에 각각 수동 주입 연동
        return DomainResources(
            pipeline_data=pipeline_data,
            raw_data=raw_data,
            recipe_titles=recipe_titles,
            sources=sources,
            router=SoolRouter(
                recipe_titles=recipe_titles,
                sources=sources,
                semantic_router=semantic_router,
                mapping_data=mapping_data,
                automaton=automaton 
            ),
            direct_lookup=DirectLookupService(raw_data),
            context_resolver=ContextResolver(
                recipes=raw_data, 
                recipe_titles=recipe_titles, 
                sources=sources, 
                domain=domain, 
                automaton=automaton 
            ),
            ids_by_title=ids_by_title,
            ids_by_source=ids_by_source,
            semantic_router=semantic_router,
            automaton=automaton
        )

    def _get_resources(self, domain: str) -> DomainResources:
        return self.resources_by_domain.get(domain, self.resources_by_domain[SoolDomain.TRADITIONAL])

    def get_context_resolver(self, domain: str) -> ContextResolver:
        return self._get_resources(domain).context_resolver

    def resolve_domain(
        self,
        question: str,
        session: SoolChatSession | None = None,
        forced_domain: str | None = None,
    ) -> str:
        """'현대' 키워드가 있거나 현대주 관련 연계 질문일 때만 현대주로 판별함."""
        if forced_domain in (SoolDomain.TRADITIONAL, SoolDomain.MODERN):
            return forced_domain

        if has_explicit_modern_keyword(question):
            return SoolDomain.MODERN

        if has_explicit_traditional_keyword(question):
            return SoolDomain.TRADITIONAL

        if session and session.current_domain == SoolDomain.MODERN:
            if session.last_action == "WAITING_FOR_SELECTION":
                return SoolDomain.MODERN

            scoped_session = self._scoped_session(session, SoolDomain.MODERN)
            context = self.get_context_resolver(SoolDomain.MODERN).resolve_context(
                question,
                scoped_session,
            )
            
            if context.is_contextual:
                return SoolDomain.MODERN
            
            traditional_resolver = self.get_context_resolver(SoolDomain.TRADITIONAL)
            traditional_titles = traditional_resolver.find_titles_in_question(question)
            traditional_sources = traditional_resolver.find_sources_in_question(question)
            
            if not traditional_titles and not traditional_sources:
                return SoolDomain.MODERN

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
        return self._scoped_session(session, domain)

    def _scoped_session(self, session: SoolChatSession, domain: str) -> SoolChatSession:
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
        target_domain = domain or self.resolve_domain(question, session)
        resources = self._get_resources(target_domain)
        return resources.router.route(question, session=session, use_semantic=False)

    def semantic_route(
        self,
        question: str,
        session: SoolChatSession | None = None,
        domain: str | None = None,
    ) -> RouteResult:
        target_domain = domain or self.resolve_domain(question, session)
        resources = self._get_resources(target_domain)
        return resources.semantic_router.route(question)

    def route(
        self,
        question: str,
        session: SoolChatSession | None = None,
        domain: str | None = None,
        is_followup: bool = False,
        use_semantic: bool = True,
    ) -> RouteResult:
        target_domain = domain or self.resolve_domain(question, session)
        resources = self._get_resources(target_domain)
        return resources.router.route(
            question, 
            session=session, 
            is_followup=is_followup,
            use_semantic=use_semantic
        )

    def retrieve(
        self,
        question: str,
        route: RouteResult | None = None,
        session: SoolChatSession | None = None,
        context: "ContextResolution | None" = None,
        domain: str = SoolDomain.TRADITIONAL,
    ) -> tuple[str, list, bool]:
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

        source_ids = set()
        if found_sources:
            for s in found_sources:
                source_ids |= resources.ids_by_source.get(s, set())

        # 확장 검색 모드(예: ~처럼, ~말고) 상태인지 판별
        is_expansion_mode = context and context.is_expansion

        is_lookup_or_detail = intent in [SoolIntent.SIMPLE_LOOKUP, SoolIntent.RECIPE_DETAIL]

        if found_titles and (not is_expansion_mode or is_lookup_or_detail) and intent != SoolIntent.INGREDIENT_SEARCH:
            for t in found_titles:
                if context and context.target_recipe_id and t == context.target_title:
                    if not source_ids:
                        continue
                
                clean_t = re.sub(r"\(.*?\)", "", t).strip()
                t_ids = resources.ids_by_title.get(t, set())
                if not t_ids:
                    recipe = resources.context_resolver.get_first_recipe_by_title(clean_t)
                    if recipe:
                        target_recipe_ids.add(str(recipe.get("recipe_id")))
                        continue
                    else:
                        continue
                    
                if context and context.is_contextual and intent != SoolIntent.COMPARE:
                    continue
                
                if intent == SoolIntent.COMPARE:
                    if source_ids:
                        intersection = t_ids & source_ids
                        if intersection:
                            target_recipe_ids |= intersection
                        else:
                            recipe = resources.context_resolver.get_first_recipe_by_title(clean_t)
                            if recipe:
                                target_recipe_ids.add(str(recipe.get("recipe_id")))
                    else:
                        recipe = resources.context_resolver.get_first_recipe_by_title(clean_t)
                        if recipe:
                            target_recipe_ids.add(str(recipe.get("recipe_id")))
                else:
                    if context and context.is_contextual and intent == SoolIntent.RECIPE_DETAIL:
                        continue
                        
                    if source_ids:
                        intersection = t_ids & source_ids
                        target_recipe_ids |= intersection if intersection else t_ids
                    else:
                        target_recipe_ids |= t_ids
        elif found_sources and not is_expansion_mode:
            target_recipe_ids |= source_ids

        if is_expansion_mode and not is_lookup_or_detail:
            target_ids_list = None
        else:
            target_ids_list = list(target_recipe_ids) if (target_recipe_ids or found_titles or found_sources or (context and context.target_recipe_id)) else None
        
        # [최적화 Bypass] 단일 타겟 조회 시 벡터서칭 바이패스하여 지연시간 단축
        # 단, 재료 검색(INGREDIENT_SEARCH)은 특정 성분이 있는/없는 다른 술들도 광범위하게 뒤져야 하므로 RAG를 타야 함
        if target_ids_list and len(target_ids_list) == 1 and intent not in [SoolIntent.RECOMMEND, SoolIntent.COMPARE, SoolIntent.INGREDIENT_SEARCH]:
            rag_engine = self._get_rag_engine(domain)
            recipe = rag_engine.recipe_map.get(target_ids_list[0])
            if recipe:
                full_content = recipe.get("raw_text", {}).get("trs_text", "")
                return question, [Document(page_content=full_content, metadata=recipe)], False
        
        docs = rag_engine.retrieve_and_rerank(
            question,
            intent=intent,
            target_recipe_ids=target_ids_list,
            is_expansion=context.is_expansion if context else False,
            context=context,
        )
        return question, docs, True

    def answer_from_docs(
        self,
        question: str,
        route: RouteResult,
        refined_query: str,
        docs: list,
        run_llm: bool = True,
        domain: str = SoolDomain.TRADITIONAL,
    ) -> AnswerResult:
        if not docs:
            return self.template_service.fallback_answer(docs, route.intent, domain=domain)

        # [정규화] template/fallback/LLM 경로 모두 고품질 텍스트 기반으로 통일
        # doc.page_content는 임베딩용 index_text 청크이므로 recipe_map에서 소개글(detail_meta.page_content) 또는 trs_text로 교체
        rag_engine = self._get_rag_engine(domain)
        enriched_docs = []
        for doc in docs:
            recipe_id = getattr(doc, "metadata", {}).get("recipe_id")
            if recipe_id and recipe_id in rag_engine.recipe_map:
                recipe = rag_engine.recipe_map[recipe_id]
                intro_text = recipe.get("detail_meta", {}).get("page_content", "")
                trs_text = recipe.get("raw_text", {}).get("trs_text", "")
                
                # 소개문구(page_content)가 있으면 검색 의도(초보자, 계절 등)가 잘 나타나므로 우선 사용, 없으면 번역문(trs_text) 사용
                display_content = intro_text if intro_text else trs_text
                if display_content:
                    enriched_docs.append(Document(
                        page_content=display_content.strip(),
                        metadata=doc.metadata,
                    ))
                    continue
            enriched_docs.append(doc)
        docs = enriched_docs

        template_answer = self.template_service.try_template_answer(refined_query, docs, route.intent, domain=domain)
        if template_answer:
            return template_answer

        if not run_llm or not self.template_service.should_call_llm(route.intent, refined_query, docs):
            return self.template_service.fallback_answer(docs, route.intent, domain=domain)

        resources = self._get_resources(domain)
        
        llm_docs = docs
        if route.target_title:
            all_ids = resources.ids_by_title.get(route.target_title, set())
            if len(all_ids) > 1 and route.intent in [SoolIntent.RECIPE_DETAIL, SoolIntent.SIMPLE_LOOKUP]:
                llm_docs = docs[:1]

        context = rag_engine.build_context(llm_docs, intent=route.intent)
        llm_result = generate_answer(refined_query, context, intent=route.intent, domain=domain)
        
        answer = llm_result.answer

        return AnswerResult(
            answer=answer,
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
        domain: str | None = None,
        run_llm: bool = True,
    ) -> PipelineResult:
        """실서비스 질문 1건 전체 처리함."""
        timings = {}
        total_start = time.perf_counter()

        domain = self.resolve_domain(question, session, forced_domain=domain)
        resources = self._get_resources(domain)
        scoped_session = self._scoped_session(session, domain)
        context = resources.context_resolver.resolve_context(question, scoped_session)
        routing_question = context.route_question or question
        log.info("Dataset domain resolved: domain=%s question=%s", domain, question)
        
        if context.context_type == ContextType.SELECTION:
            recipe, message = resources.direct_lookup.handle_selection(session, question)
            answer = message or self.formatter.direct_recipe(recipe)
            timings["total_ms"] = self._elapsed_ms(total_start)
            
            recipe_id = recipe.get("recipe_id") if recipe else None
            retrieval = {
                "refined_query": question,
                "is_followup": context.is_contextual,
                "domain": domain,
                "collection": recipe_collection_name(domain),
                "rag_used": False,
                "selected_index": None,
                "context_type": context.context_type,
                "followup_reason": followup_reason(context, session),
                "route_question": routing_question,
                "search_question": question,
                "reference_recipe_ids": [recipe_id] if recipe_id else [],
                "target_recipe_id": recipe_id,
                "docs": [],
            }
            
            if recipe:
                update_current_from_recipe(
                    session,
                    recipe,
                    SoolIntent.SIMPLE_LOOKUP,
                    question,
                    domain=domain,
                )
            session.current_domain = domain
            session.update(question, answer)
            return PipelineResult(question, answer, RouteResult(SoolIntent.SIMPLE_LOOKUP, 1.0), False, "direct_lookup", timings=timings, retrieval=retrieval)

        t0 = time.perf_counter()
        route = self.route(routing_question, session=scoped_session, domain=domain, is_followup=context.is_contextual)
        route = resources.context_resolver.adjust_context_route(question, route, context)
        route = resources.context_resolver.merge_context_matches(route, context)
        timings["route_ms"] = self._elapsed_ms(t0)

        # RAG 검색용 쿼리는 불필요한 도메인 키워드(전통주, 술 등)를 제거하여 검색 품질 확보
        search_question = strip_domain_keyword(context.search_question or routing_question, domain)

        # 2단계 방어선: 확신도 최하위 조기 종료 방어선 완화 (0.1)
        # UNKNOWN이더라도 RAG가 원본 질문을 통해 해결할 가능성을 열어둠
        if route.intent == SoolIntent.UNKNOWN and route.confidence < 0.1:
            final_answer = "관련 정보를 찾지 못했습니다."
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.current_domain = domain
            session.update(question, final_answer)
            return PipelineResult(question, final_answer, route, False, "low_confidence", timings=timings)

        if route.intent == SoolIntent.GREETING:
            answer = self.formatter.greeting(domain=domain)
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.current_domain = domain
            session.update(question, answer)
            return PipelineResult(question, answer, route, False, "greeting", timings=timings)

        if route.intent == SoolIntent.HELP:
            answer = self.formatter.help(domain=domain)
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.current_domain = domain
            session.update(question, answer)
            return PipelineResult(question, answer, route, False, "help", timings=timings)

        if route.intent == SoolIntent.OUT_OF_DOMAIN:
            answer = self.formatter.out_of_domain(domain=domain)
            timings["total_ms"] = self._elapsed_ms(total_start)
            session.current_domain = domain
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
                
                recipe_id = recipe.get("recipe_id")
                retrieval = {
                    "refined_query": question,
                    "is_followup": context.is_contextual,
                    "domain": domain,
                    "collection": recipe_collection_name(domain),
                    "rag_used": False,
                    "selected_index": None,
                    "context_type": context.context_type,
                    "followup_reason": followup_reason(context, session),
                    "route_question": routing_question,
                    "search_question": question,
                    "reference_recipe_ids": [recipe_id] if recipe_id else [],
                    "target_recipe_id": recipe_id,
                    "docs": [],
                }
                session.current_domain = domain
                session.update(question, answer)
                return PipelineResult(question, answer, route, False, "direct_lookup", timings=timings, retrieval=retrieval)

        search_question = strip_domain_keyword(context.search_question or routing_question, domain)

        t1 = time.perf_counter()
        
        # 상세 연계 질문이면서 타겟 ID가 명확히 지정되어 있을 때 불필요한 벡터서칭 바이패스 
        is_direct_fetch = (context.target_recipe_id is not None and 
                           route.intent != SoolIntent.COMPARE and
                          (route.intent == SoolIntent.RECIPE_DETAIL or context.is_contextual))
        
        rag_used = False
        if is_direct_fetch:
            refined_query = search_question
            rag_engine = self._get_rag_engine(domain)
            recipe = rag_engine.recipe_map.get(context.target_recipe_id)
            if recipe:
                full_content = recipe.get("raw_text", {}).get("trs_text", "")
                docs = [Document(page_content=full_content, metadata=recipe)]
            else:
                docs = []
        else:
            refined_query, docs, rag_used = self.retrieve(search_question, route, session=None, context=context, domain=domain)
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
        answer_result.rag_called = rag_used
        timings["answer_ms"] = self._elapsed_ms(t2)
        timings["total_ms"] = self._elapsed_ms(total_start)

        final_answer = answer_result.answer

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
            "rag_used": not is_direct_fetch,
            "selected_index": settings.modern_faiss_index_name if domain == SoolDomain.MODERN else "index",
            "context_type": context.context_type,
            "followup_reason": followup_reason(context, session),
            "route_question": routing_question,
            "search_question": search_question,
            "reference_recipe_ids": reference_recipe_ids(context, docs, answer=final_answer),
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
        return round((time.perf_counter() - start) * 1000, 2)


_engine: SoolMasterEngine | None = None
_engine_lock = asyncio.Lock()


def get_engine() -> SoolMasterEngine:
    if _engine is None:
        raise RuntimeError("SoolMasterEngine is not initialized. Use get_engine_async().")
    return _engine


async def get_engine_async() -> SoolMasterEngine:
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
    if _engine is None:
        return
    if domain in (None, SoolDomain.TRADITIONAL):
        _engine.resources_by_domain[SoolDomain.TRADITIONAL].rag_engine = None
    if domain in (None, SoolDomain.MODERN):
        _engine.resources_by_domain[SoolDomain.MODERN].rag_engine = None

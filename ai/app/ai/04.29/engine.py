"""2026-04-29 CLI 프로토타입 파이프라인 실행기."""

import json

from config import settings
from router import SoolRouter, SoolIntent
from rag import RAGEngine, SoolChatSession
from direct_lookup import DirectLookupService
from response_formatter import ResponseFormatter
from semantic_router import SemanticRouter


class SoolMasterEngine:
    def __init__(self):
        with open(settings.data_path, "r", encoding="utf-8") as f:
            self.raw_data = json.load(f)

        self.recipe_titles = list(set(
            item.get("title", "")
            for item in self.raw_data
            if item.get("title")
        ))

        self.sources = list(set(
            item.get("source") or item.get("book_name")
            for item in self.raw_data
            if item.get("source") or item.get("book_name")
        ))

        self.semantic_router = SemanticRouter()
        
        self.router = SoolRouter(
            recipe_titles=self.recipe_titles,
            sources=self.sources,
            semantic_router=self.semantic_router
        )

        self.direct_lookup = DirectLookupService(self.raw_data)
        self.rag_engine = RAGEngine()
        self.formatter = ResponseFormatter()

    def handle_request(self, session: SoolChatSession, user_input: str):
        route = self.router.route(user_input, session)

        if route.intent == SoolIntent.FOLLOWUP:
            recipe, message = self.direct_lookup.handle_selection(session, user_input)

            if message:
                return message

            return self.formatter.direct_recipe(recipe)

        if route.intent == SoolIntent.GREETING:
            return self.formatter.greeting()

        if route.intent == SoolIntent.HELP:
            return self.formatter.help()

        if route.intent == SoolIntent.OUT_OF_DOMAIN:
            return self.formatter.out_of_domain()

        if route.intent == SoolIntent.SIMPLE_LOOKUP:
            recipe, message = self.direct_lookup.lookup(
                session=session,
                title=route.target_title,
                source=route.found_sources,
            )

            if message:
                return message

            if recipe:
                return self.formatter.direct_recipe(recipe)

        # SIMPLE_LOOKUP 실패 or 복합 질문은 RAG
        answer, _ = self.rag_engine.ask(
            session=session,
            user_input=user_input,
            intent=route.intent,
            found_titles=getattr(route, 'found_titles', None),
            found_sources=getattr(route, 'found_sources', None)
        )

        return (
        f"{answer}\n\n"
        f"---\n"
        f"🧭 질문 분류: {route.intent} "
        f"(confidence={route.confidence:.2f})"
    )
        

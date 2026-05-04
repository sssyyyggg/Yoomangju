"""Follow-up and session-context handling for the sool pipeline."""

import re
from collections.abc import Callable

from app.ai.sool_pipeline.llm import rewrite_followup_question
from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import ContextResolution, ContextType, RouteResult, SoolIntent


class ContextResolver:
    def __init__(self, recipes: list[dict], recipe_titles: list[str], sources: list[str]):
        self.recipes = recipes
        self.recipe_titles = recipe_titles
        self.sources = sources

    def resolve_context(self, question: str, session: SoolChatSession) -> ContextResolution:
        explicit_titles = self.find_titles_in_question(question)
        explicit_sources = self.find_sources_in_question(question)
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
                search_question=self._with_current_and_explicit_context(
                    question, session, explicit_titles, explicit_sources
                ),
                target_recipe_id=session.current_recipe_id,
                target_title=session.current_title,
                target_source=session.current_source,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        if explicit_titles:
            recipe = self.find_recipe_by_title(explicit_titles[0], explicit_sources)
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

    def adjust_context_route(self, question: str, route: RouteResult, context: ContextResolution) -> RouteResult:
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
                return RouteResult(
                    intent=self._infer_followup_intent(question),
                    confidence=max(route.confidence, 0.75),
                    target_title=route.target_title,
                    target_source=route.target_source,
                    found_titles=route.found_titles,
                    found_sources=route.found_sources,
                )
        return route

    def merge_context_matches(self, route: RouteResult, context: ContextResolution) -> RouteResult:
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

    def realign_context_docs(
        self,
        refined_query: str,
        docs: list,
        route: RouteResult,
        context: ContextResolution,
        retrieve: Callable[[str, RouteResult, SoolChatSession | None], tuple[str, list]],
    ) -> tuple[str, list]:
        if context.context_type == ContextType.RESULT_LIST:
            result_ids = {item.get("recipe_id") for item in context.last_results if item.get("recipe_id")}
            if not result_ids:
                return refined_query, docs
            scoped_docs = [doc for doc in docs if getattr(doc, "metadata", {}).get("recipe_id") in result_ids]
            other_docs = [doc for doc in docs if getattr(doc, "metadata", {}).get("recipe_id") not in result_ids]
            return refined_query, scoped_docs + other_docs

        if context.context_type != ContextType.RECIPE or not context.target_recipe_id:
            return refined_query, docs

        reference_titles = set(self.context_reference_titles(context))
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

        retry_refined_query, retry_docs = retrieve(context.search_question, route, None)
        return retry_refined_query, retry_docs or docs

    def context_reference_titles(self, context: ContextResolution) -> list[str]:
        titles = []
        for title in [context.target_title, *context.explicit_titles]:
            if title and title not in titles:
                titles.append(title)
        return titles

    def context_reference_sources(self, context: ContextResolution) -> list[str]:
        sources = []
        for source in [context.target_source, *context.explicit_sources]:
            if source and source not in sources:
                sources.append(source)
        return sources

    def find_titles_in_question(self, question: str) -> list[str]:
        return self._find_matches(question, self.recipe_titles)

    def find_sources_in_question(self, question: str) -> list[str]:
        return self._find_matches(question, self.sources)

    def find_recipe_by_title(self, title: str, sources: list[str] | None = None) -> dict | None:
        matches = [item for item in self.recipes if item.get("title") == title]
        if sources:
            source_set = set(sources)
            specific = [
                item for item in matches
                if (item.get("source") or item.get("book_name")) in source_set
            ]
            if len(specific) == 1:
                return specific[0]
            return None
        return matches[0] if len(matches) == 1 else None

    def question_has_known_title(self, question: str) -> bool:
        return bool(self.find_titles_in_question(question))

    def _looks_like_selection_input(self, question: str, session: SoolChatSession) -> bool:
        q = question.strip()
        if re.fullmatch(r"\d+", q):
            return True
        for recipe in session.pending_results:
            source = recipe.get("source") or recipe.get("book_name")
            if source and source in q:
                return True
        return False

    def _looks_like_recipe_context_question(self, question: str, session: SoolChatSession) -> bool:
        if not session.current_recipe_id:
            return False
        if self.question_has_known_title(question):
            return False
        q = question.strip()
        markers = [
            "이거", "그거", "얘", "이 술", "그 술", "이 레시피", "그 레시피",
            "여기", "해당", "앞에서", "방금", "재료", "과정", "방법", "출처",
            "얼마나", "비율", "도수", "발효", "숙성",
        ]
        return any(marker in q for marker in markers) or len(q) <= 18

    def _has_current_recipe_reference(self, question: str, session: SoolChatSession) -> bool:
        if not session.current_recipe_id:
            return False
        q = question.strip()
        markers = ["이거", "그거", "얘", "이 술", "그 술", "이 레시피", "그 레시피", "해당", "방금"]
        return any(marker in q for marker in markers)

    def _looks_like_result_scope_question(self, question: str, session: SoolChatSession) -> bool:
        if not session.last_results:
            return False
        if self.question_has_known_title(question):
            return False
        q = question.strip()
        markers = ["이 중", "그 중", "목록", "결과", "추천한", "위에", "앞에서", "방금"]
        return any(marker in q for marker in markers)

    @staticmethod
    def _with_current_recipe_context(question: str, session: SoolChatSession) -> str:
        parts = [session.current_source, session.current_title, question]
        return " ".join(part for part in parts if part)

    @staticmethod
    def _with_current_and_explicit_context(
        question: str,
        session: SoolChatSession,
        titles: list[str],
        sources: list[str],
    ) -> str:
        parts = [session.current_source, session.current_title, *sources, *titles, question]
        return " ".join(part for part in parts if part)

    @staticmethod
    def _with_last_results_context(question: str, session: SoolChatSession) -> str:
        titles = [item.get("title") for item in session.last_results[:5] if item.get("title")]
        return " ".join(titles + [question])

    @staticmethod
    def _rewrite_before_route(question: str, session: SoolChatSession, is_context_followup: bool) -> str:
        if session.last_action == "WAITING_FOR_SELECTION" or not is_context_followup:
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

    @staticmethod
    def _infer_followup_intent(question: str) -> str:
        if any(word in question for word in ["비교", "차이", "다른 점"]):
            return SoolIntent.COMPARE
        if any(word in question for word in ["추천", "비슷", "좋은"]):
            return SoolIntent.RECOMMEND
        return SoolIntent.RECIPE_DETAIL

    @staticmethod
    def _find_matches(query: str, candidates: list[str]) -> list[str]:
        found = []
        for value in candidates:
            base = re.sub(r"\(.*?\)", "", value).strip()
            if base and base in query and value not in found:
                found.append(value)

        filtered = []
        for value in found:
            base = re.sub(r"\(.*?\)", "", value).strip()
            is_sub = any(
                value != other
                and base in re.sub(r"\(.*?\)", "", other).strip()
                and len(base) < len(re.sub(r"\(.*?\)", "", other).strip())
                for other in found
            )
            if not is_sub:
                filtered.append(value)
        return filtered

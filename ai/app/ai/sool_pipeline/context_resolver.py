
import re
from collections.abc import Callable

from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import ContextResolution, ContextType, RouteResult, SoolDomain, SoolIntent


class ContextResolver:
    def __init__(
        self,
        recipes: list[dict],
        recipe_titles: list[str],
        sources: list[str],
        domain: str = SoolDomain.TRADITIONAL,
    ):
        self.recipes = recipes
        self.recipe_titles = recipe_titles
        self.sources = sources
        self.domain = domain
        
        #타이틀 캐싱
        self._clean_titles = {
            title: re.sub(r"\(.*?\)", "", title).strip() 
            for title in self.recipe_titles if title
        }
        self._clean_sources = {
            source: re.sub(r"\(.*?\)", "", source).strip() 
            for source in self.sources if source
        }

    def resolve_context(self, question: str, session: SoolChatSession) -> ContextResolution:
        q = question.strip()
        explicit_titles = self.find_titles_in_question(q)
        explicit_sources = self.find_sources_in_question(q)
        
        has_current_ref = self._has_current_recipe_reference(q, session)
        is_comparison = self._is_comparison_question(q)
        # '다른', '또', '더' 등이 포함되면 기존 결과를 제외하고 새로운 것을 찾는 확장 모드로 판단
        is_expansion = any(k in q for k in ["다른", "또", "더"])

        if session.last_action == "WAITING_FOR_SELECTION" and self._looks_like_selection_input(q, session):
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.SELECTION,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                is_expansion=is_expansion,
            )

        # 명시적으로 술 이름을 2개 이상 언급했다면 맥락을 무시하고 깨끗하게 새로 검색함
        if len(explicit_titles) >= 2:
            return ContextResolution(
                is_contextual=False,
                context_type=ContextType.RECIPE,
                route_question=q,
                search_question=q,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        # 비교 질문이거나 명시적 참조가 있으면서 새로운 술 이름이 나온 경우 (연계 비교)
        if (has_current_ref or (session.current_recipe_id and is_comparison)) and explicit_titles:
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.RECIPE,
                route_question=q,
                search_question=self._with_current_and_explicit_context(
                    q, session, explicit_titles, explicit_sources
                ),
                target_recipe_id=session.current_recipe_id,
                target_title=session.current_title,
                target_source=session.current_source,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                is_expansion=is_expansion,
            )

        if explicit_titles:
            recipe = self.find_recipe_by_title(explicit_titles[0], explicit_sources)
            if recipe:
                return ContextResolution(
                    is_contextual=False,
                    context_type=ContextType.RECIPE,
                    route_question=q,
                    search_question=q,
                    target_recipe_id=recipe.get("recipe_id"),
                    target_title=recipe.get("title"),
                    target_source=recipe.get("source") or recipe.get("book_name"),
                    explicit_titles=explicit_titles,
                    explicit_sources=explicit_sources,
                )

        if self._looks_like_result_scope_question(q, session):
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.RESULT_LIST,
                route_question=q,
                search_question=self._with_last_results_context(q, session),
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                last_results=session.last_results,
                is_expansion=is_expansion,
            )

        if self._looks_like_recipe_context_question(q, session):
            route_question = q
            search_question = self._with_current_recipe_context(q, session)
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
                is_expansion=is_expansion,
            )

        return ContextResolution(route_question=q, search_question=q)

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
        return self._find_matches_fast(question, self.recipe_titles, self._clean_titles)

    def find_sources_in_question(self, question: str) -> list[str]:
        return self._find_matches_fast(question, self.sources, self._clean_sources)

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
        # 취소 명령어는 선택 입력으로 인정하여 handle_selection에서 처리
        if any(w in q for w in ["취소", "그만", "아니", "처음", "종료"]):
            return True
        if re.fullmatch(r"\d+", q):
            return True
        for recipe in session.pending_results:
            source = recipe.get("source") or recipe.get("book_name")
            if source and source in q:
                return True
        return False

    def _is_comparison_question(self, q: str) -> bool:
        comp_markers = ["차이", "비교", "다른점", "다름", "비슷", "공통"]
        return any(m in q for m in comp_markers)

    def _looks_like_recipe_context_question(self, question: str, session: SoolChatSession) -> bool:
        if not session.current_recipe_id:
            return False
        if self.question_has_known_title(question):
            return False
        q = question.strip()
        
        #  명시적인 연계 마커
        markers = [
            "이거", "그거", "얘", "이 술", "그 술", "이 레시피", "그 레시피",
            "여기", "해당", "앞에서", "방금", "재료", "과정", "방법", "출처",
            "얼마나", "비율", "도수", "발효", "숙성", "이 책", "그 책", "저 책", "이 문헌", "그 문헌", "저 문헌",
            "비교", "비슷", "공통","방금","아까", "다른", "더"
        ]
        has_marker = any(marker in q for marker in markers)

        if has_marker:
            return True

        # [개선] 지시어가 없더라도 술의 특정 속성을 묻는 질문은 연계로 인정
        attribute_markers = [
            "맛", "향", "도수", "재료", "성분", "방법", "과정", "출처", "문헌", "내용", "특징", "비율",
            "계절", "양조장", "어울리는", "가격", "용량", "도수", "지역", "음식", "안주"
        ]
        # 문장 길이를 20자로 완화하여 자연스러운 질문도 수용
        if len(q) <= 20 and any(m in q for m in attribute_markers):
            # 단, 검색 의도가 명확한 키워드가 포함되면 새로운 검색으로 간주
            search_markers = ["추천", "찾아", "검색", "있음", "있나", "있어", "있나요", "알려줘", "뭐야", "뭐있"]
            if not any(m in q for m in search_markers):
                return True

        if self._looks_like_new_search_question(q):
            return False

        # 마커가 없는데 새로운 검색 키워드(부정어 포함)가 있는 경우는 연계 제외
        if any(m in q for m in ["추천", "알려줘", "안들", "안 들", "빼고", "제외", "넣지", "없는"]):
            return False

        # 현대주는 짧은 질문 휴리스틱을 끄고, 전통주만 기존 보수 규칙 유지
        if self.domain == SoolDomain.MODERN:
            return False

        #너무 짧은 질문은 마커가 없어도 연계로 추측
        return len(q) <= 12 and not any(m in q for m in ["술", "레시피"])

    def _has_current_recipe_reference(self, question: str, session: SoolChatSession) -> bool:
        if not session.current_recipe_id:
            return False
        q = question.strip()
        markers = ["이거", "그거", "얘", "이 술", "그 술", "이 레시피", "그 레시피", "해당", "방금", "이 책", "그 책", "저 책", "이 문헌", "그 문헌", "저 문헌"]
        return any(marker in q for marker in markers)

    def _looks_like_result_scope_question(self, question: str, session: SoolChatSession) -> bool:
        if not session.last_results:
            return False
            
        q = question.strip()
        # [우선순위 상향] 명시적인 지시어 패턴 (공백 제거 후 매칭하여 유연성 확보)
        # 지시어가 있으면 술 이름이 있더라도 연계(목록 필터링)로 볼 확률이 높음
        markers = ["이 중", "그 중", "목록", "결과", "추천한", "위에", "앞에서", "방금", "이중", "그중", "다시", "한번더", "한번 더", "다른", "더"]
        q_no_space = q.replace(" ", "")
        if any(marker.replace(" ", "") in q_no_space for marker in markers):
            return True

        if self.question_has_known_title(question):
            return False
            
        # 지시어가 없더라도 이전 인텐트가 추천/검색이었고 질문이 필터링 성격이면 목록 연계로 인정
        if session.current_intent in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH]:
            # 질문에 새로운 술 이름이 없고, 명시적인 '필터링' 종결어미(~로, ~거 등)가 있는 경우만 연계로 인정
            if not self.question_has_known_title(question):
                 # "~로", "~거", "~것", "~꺼" 등 결과를 좁히는 뉘앙스인 경우
                 refinement_endings = ["로", "거", "것", "꺼", "루"]
                 is_refinement = any(q.endswith(e) or q.endswith(e + "요") or q.endswith(e + "로") for e in refinement_endings)
                 
                 # 혹은 질문이 매우 짧은 키워드 형태인 경우 (예: "도수 높은")
                 if is_refinement or len(q) <= 8:
                     # 단, "있음?", "찾아줘" 같은 새로운 검색 종결어는 제외
                     if any(m in q for m in ["있음", "있나", "있니", "찾아", "검색"]):
                         return False
                     return True
                 
        return False

    def _looks_like_new_search_question(self, question: str) -> bool:
        """연계보다 새 검색으로 봐야 하는 탐색형/조건형 질문 패턴을 판단함."""
        q = question.strip()
        common_markers = [
            "추천",
            "알려줘",
            "찾아줘",
            "뭐 있어",
            "리스트",
            "목록",
            "빼고",
            "제외",
            "없는",
            "안 들",
            "안들",
            "넣지",
            "들어간",
            "들어가는",
            "어울리는",
            "잘 맞는",
            "같이 마시기 좋은",
            "먹기 좋은",
            "마시기 좋은",
            "페어링",
        ]
        if any(marker in q for marker in common_markers):
            return True

        if self.domain != SoolDomain.MODERN:
            return False

        modern_markers = [
            "도수 낮",
            "도수 높",
            "도수 이하",
            "도수 이상",
            "초보",
            "선물",
            "가벼운",
            "달달",
            "상큼",
            "깔끔",
            "과일 향",
            "탄산",
            "안주",
        ]
        return any(marker in q for marker in modern_markers)

    @staticmethod
    def _with_current_recipe_context(question: str, session: SoolChatSession) -> str:
        parts = [session.last_query, session.current_source, session.current_title, question]
        return " ".join(part for part in parts if part).strip()

    @staticmethod
    def _with_current_and_explicit_context(
        question: str,
        session: SoolChatSession,
        titles: list[str],
        sources: list[str],
    ) -> str:
        parts = [session.last_query, session.current_source, session.current_title, *sources, *titles, question]
        return " ".join(part for part in parts if part).strip()

    @staticmethod
    def _with_last_results_context(question: str, session: SoolChatSession) -> str:
        titles = [item.get("title") for item in session.last_results[:5] if item.get("title")]
        parts = [session.last_query] + titles + [question]
        return " ".join(part for part in parts if part).strip()

    @staticmethod
    def _infer_followup_intent(question: str) -> str:
        if any(word in question for word in ["비교", "차이", "다른 점"]):
            return SoolIntent.COMPARE
        if any(word in question for word in ["추천", "비슷", "좋은"]):
            return SoolIntent.RECOMMEND
        return SoolIntent.RECIPE_DETAIL

    def _find_matches_fast(self, query: str, original_list: list[str], clean_map: dict[str, str]) -> list[str]:
        found = []
        for value in original_list:
            base = clean_map.get(value, "")
            if not base:
                continue

            # 3글자 이상은 포함 여부만 체크
            if len(base) >= 3:
                if base in query and value not in found:
                    found.append(value)
            # 1-2글자는 독립 단어/조사 결합 시에만 인정
            else:
                pattern = rf"(?:^|\s){re.escape(base)}(?:$|\s|[은는이가을를의도만])"
                if re.search(pattern, query) and value not in found:
                    found.append(value)

        filtered = []
        for value in found:
            base = clean_map.get(value, "")
            is_sub = any(
                value != other
                and base in clean_map.get(other, "")
                and len(base) < len(clean_map.get(other, ""))
                for other in found
            )
            if not is_sub:
                filtered.append(value)
        return filtered

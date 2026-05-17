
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
        
        q_no_space = q.replace(" ", "")
        has_current_ref = self._has_current_recipe_reference(q, session)
        is_comparison = self._is_comparison_question(q)
        
        expansion_pattern = r"(다른|또|더|처럼|같이|말고|외에|제외하고)"
        refine_markers = [r"좁혀", r"골라", r"결과\s*에서", r"결과\s*내", r"결과\s*중"]
        is_expansion = bool(re.search(expansion_pattern, q)) and not any(re.search(m, q) for m in refine_markers)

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

        # 2. 명시적 연계 비교 (기존 술 + 새로운 술)
        if (has_current_ref or (session.current_recipe_id and is_comparison)) and explicit_titles:
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.RECIPE,
                route_question=q,
                search_question=q,  # 쿼리에 술 이름을 합치지 않고 질문만 전달 (순도 유지)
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
            final_expansion = is_expansion
            if re.search(r"(둘|이|그)\s*중", q):
                final_expansion = False
            
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.RESULT_LIST,
                route_question=q,
                search_question=self._with_last_results_context(q, session),
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                last_results=session.last_results,
                is_expansion=final_expansion,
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
            # [개선] 라우터가 매우 높은 확신도로 잡은 SIMPLE_LOOKUP(규칙 기반 등)은 덮어씌우지 않고 존중함
            if route.intent == SoolIntent.SIMPLE_LOOKUP and route.confidence >= 0.95:
                return route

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

        retry_refined_query, retry_docs, _ = retrieve(context.search_question, route, None)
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
        if not matches:
            return None
            
        if sources:
            source_set = set(sources)
            specific = [
                item for item in matches
                if (item.get("source") or item.get("book_name")) in source_set
            ]
            if specific:
                return specific[0]

        return matches[0] if len(matches) == 1 else None

    def get_first_recipe_by_title(self, title: str) -> dict | None:
        """중복 여부와 상관없이 해당 이름의 첫 번째 레시피를 반환함."""
        matches = [item for item in self.recipes if item.get("title") == title]
        return matches[0] if matches else None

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
        comp_markers = r"비교|차이|다른\s*점|다름|비슷|공통|보다|더"
        return bool(re.search(comp_markers, q))

    def _looks_like_recipe_context_question(self, question: str, session: SoolChatSession) -> bool:
        if not session.current_recipe_id:
            return False
        # "소주", "청주" 등 일반 명사이면서 레시피 제목인 경우 예외 처리
        generic_titles = ["소주", "청주", "탁주", "약주", "백주", "과하주"]
        titles_in_q = self.find_titles_in_question(question)
        
        # 발견된 타이틀이 모두 일반 명사라면 새 술 검색이 아니라 이전 맥락의 속성(재료 등)일 가능성을 열어둠
        is_only_generic = bool(titles_in_q) and all(t in generic_titles for t in titles_in_q)
        
        if titles_in_q and not is_only_generic:
            return False
        q = question.strip()
        
        # 명시적인 연계 마커 (정규식으로 유연하게 매칭)
        markers = [
            r"이\s*거", r"그\s*거", "얘", r"이\s*술", r"그\s*술", r"이\s*레시피", r"그\s*레시피",
            "해당", "앞에서", r"방금\s*그", "방금", "재료", "과정", "방법", "출처",
            "얼마나", "비율", "도수", "발효", "숙성", r"이\s*책", r"그\s*책", r"저\s*책", r"이\s*문헌", r"그\s*문헌", r"저\s*문헌",
            "비교", "비슷", "공통", "방금", "아까", "다른", "더", "보다"
        ]
        has_marker = any(re.search(marker, q) for marker in markers)

        if has_marker:
            return True

        # [개선] 지시어가 없더라도 술의 특정 속성을 묻는 질문은 연계로 인정
        attribute_markers = [
            "맛", "향", "도수", "재료", "성분", "방법", "과정", "출처", "문헌", "내용", "특징", "비율",
            "계절", "양조장", "어울리는", "가격", "용량", "도수", "지역", "음식", "안주"
        ]
        # 문장 길이를 20자로 완화하여 자연스러운 질문도 수용
        if len(q) <= 20 and any(re.search(m, q) for m in attribute_markers):
            # 단, 검색 의도가 명확한 키워드가 포함되면 새로운 검색으로 간주
            search_markers = ["추천", "찾아", "검색", "있음", "있나", "있어", "있나요", "알려줘", "뭐야", "뭐있"]
            if not any(re.search(m, q) for m in search_markers):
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
        markers = [r"이\s*거", r"그\s*거", "얘", r"이\s*술", r"그\s*술", r"이\s*레시피", r"그\s*레시피", "해당", r"방금\s*그", "방금", r"이\s*책", r"그\s*책", r"저\s*책", r"이\s*문헌", r"그\s*문헌", r"저\s*문헌"]
        return any(re.search(marker, q) for marker in markers)

    def _looks_like_result_scope_question(self, question: str, session: SoolChatSession) -> bool:
        if not session.last_results:
            return False
            
        q = question.strip()
        # [우선순위 상향] 명시적인 지시어 패턴 (정규식 매칭으로 유연성 확보)
        markers = [
            r"둘\s*중", r"이\s*중", r"그\s*중", "목록", "결과", "추천한", "위에", "앞에서", "방금", 
            r"그거\s*중에", "중에서", "다시", r"한\s*번\s*더", "다른", "더", "좁혀", "필터", "골라"
        ]
        if any(re.search(marker, q) for marker in markers):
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
            "검색",
            "찾아",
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
        # 술 이름을 직접 붙이지 않고 질문만 사용 (필터링은 ID로 처리됨)
        return question.strip()

    @staticmethod
    def _with_current_and_explicit_context(
        question: str,
        session: SoolChatSession,
        titles: list[str],
        sources: list[str],
    ) -> str:
        # 명시적으로 언급된 타이틀/출처만 포함하여 분석에 도움을 줌
        parts = sources + titles + [question]
        return " ".join(part for part in parts if part).strip()

    @staticmethod
    def _with_last_results_context(question: str, session: SoolChatSession) -> str:
        # 이전 목록의 이름을 주입하지 않고 깨끗한 질문만 전달
        return question.strip()

    @staticmethod
    def _infer_followup_intent(question: str) -> str:
        q = question or ""
        if re.search(r"비교|차이|다른\s*점|어느|더|어떤\s*게", q):
            return SoolIntent.COMPARE
        if re.search(r"추천|비슷|좋은|어울려", q):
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

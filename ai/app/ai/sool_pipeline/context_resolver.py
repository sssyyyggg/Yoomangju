import re
from collections.abc import Callable
import ahocorasick
from kiwipiepy import Kiwi

from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import ContextResolution, ContextType, RouteResult, SoolDomain, SoolIntent


class ContextResolver:
    def __init__(
        self,
        recipes: list[dict],
        recipe_titles: list[str],
        sources: list[str],
        domain: str = SoolDomain.TRADITIONAL,
        automaton: ahocorasick.Automaton = None,
    ):
        self.recipes = recipes
        self.recipe_titles = recipe_titles
        self.sources = sources
        self.domain = domain
        
        # 1.  형태소 분석기 Kiwi 초기화
        self.kiwi = Kiwi()
        
        # 2. 괄호 정제 매핑 생성
        self._clean_titles = {
            title: re.sub(r"\(.*?\)", "", title).strip() 
            for title in self.recipe_titles if title
        }
        self._clean_sources = {
            source: re.sub(r"\(.*?\)", "", source).strip() 
            for source in self.sources if source
        }

        # 3.  Aho-Corasick 고속 탐색 오토마톤 
        if automaton is not None:
            self.automaton = automaton
        else:
            self.automaton = ahocorasick.Automaton()
            for original, clean in self._clean_titles.items():
                if clean:
                    self.automaton.add_word(clean, ("TITLE", original))
            for original, clean in self._clean_sources.items():
                if clean:
                    self.automaton.add_word(clean, ("SOURCE", original))
            self.automaton.make_automaton()

    def resolve_context(self, question: str, session: SoolChatSession) -> ContextResolution:
        q = question.strip()
        
        # 무의미한 감탄사/대답/온점 가득한 질문 방어선 (e.g. "음...", "ㅋㅋㅋ", "...")
        if self.is_meaningless_query(q):
            return ContextResolution(
                is_contextual=False,
                context_type=ContextType.NONE,
                route_question=q,
                search_question=q,
            )
            
        # Aho-Corasick 기반 Pseudo-NER 엔진 가동 
        explicit_titles = self.find_titles_in_question(q)
        explicit_sources = self.find_sources_in_question(q)
        
        is_comparison = self._is_comparison_question(q)
        
        expansion_pattern = r"(다른|또|더|처럼|같이|말고|외에|제외하고)"
        refine_markers = [r"좁혀", r"골라", r"결과\s*에서", r"결과\s*내", r"결과\s*중"]
        is_expansion = bool(re.search(expansion_pattern, q)) and not any(re.search(m, q) for m in refine_markers)

        # 만약 입력어와 완전히 일치하는 명시적 술 이름이 존재하고, 다른 세부 수식어나 속성 질문이 없는 순수 제목 입력인 경우 독립 검색으로 리셋
        if explicit_titles and len(explicit_titles) == 1:
            q_clean = q.strip()
            title_len = len(explicit_titles[0])
            if len(q_clean) <= title_len + 2:
                return ContextResolution(
                    is_contextual=False,
                    context_type=ContextType.RECIPE,
                    route_question=q,
                    search_question=q,
                    explicit_titles=explicit_titles,
                    explicit_sources=explicit_sources,
                )

        # 1. 선택 컨텍스트 우선 판단 
        is_pure_number = bool(re.fullmatch(r"\d+", q))
        is_waiting = session.last_action == "WAITING_FOR_SELECTION"
        
        if (is_waiting or is_pure_number) and self._looks_like_selection_input(q, session):
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.SELECTION,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                is_expansion=is_expansion,
            )

        # 2. 명시적 새 검색 판단 (의도가 확실한 독립 질문 리셋)
        # 명시적으로 술 이름을 2개 이상 언급했거나, 강력한 새 검색 종결어가 있으면서 (새로운 술 이름이 명시되었거나 기존 컨텍스트가 없는 경우) 무조건 새 검색
        # 단, 비교 질문(is_comparison)이면서 기존 술 컨텍스트가 있는 경우는 새 검색으로 오판하지 않음
        is_explicit_reset = (
            (self._has_explicit_search_intent(q) or self._looks_like_new_search_question(q))
            and (bool(explicit_titles) or not session.current_recipe_id)
            and not (is_comparison and session.current_recipe_id)
        )
        if len(explicit_titles) >= 2 or is_explicit_reset:
            return ContextResolution(
                is_contextual=False,
                context_type=ContextType.RECIPE,
                route_question=q,
                search_question=q,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        # 3. 명시적 연계 비교 판단 (기존 술 Context + 새로운 술 언급) 
        has_current_ref = self._has_current_recipe_reference(q, session)
        
        # 신규 검색/추천 의도가 뚜렷하면서 지시대명사가 없고, 기존 활성 술과 다른 신규 술만 언급된 경우 연계 비교에서 제외하여 독립 검색으로 유도
        is_independent_recommend = (
            (self._has_explicit_search_intent(q) or self._looks_like_new_search_question(q))
            and not has_current_ref
            and explicit_titles
            and explicit_titles[0] != session.current_title
            and not (session.current_title and session.current_title in q)
        )
        
        if not is_independent_recommend and (has_current_ref or (session.current_recipe_id and is_comparison)) and explicit_titles:
            target_id = session.current_recipe_id
            target_title = session.current_title
            target_source = session.current_source
            
            # 비교가 아닌 단순 확인/되묻기(예: 삼해주는 ~라며)인 경우 언급된 술의 정보를 타겟팅
            if not is_comparison and explicit_titles[0] != session.current_title:
                mentioned_recipe = self._resolve_mentioned_recipe(explicit_titles[0], explicit_sources, session)
                if mentioned_recipe:
                    target_id = mentioned_recipe.get("recipe_id")
                    target_title = mentioned_recipe.get("title")
                    target_source = mentioned_recipe.get("source") or mentioned_recipe.get("book_name")

            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.RECIPE,
                route_question=q,
                search_question=q,  
                target_recipe_id=target_id,
                target_title=target_title,
                target_source=target_source,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                is_expansion=is_expansion,
            )

        # 단일 술 이름이 명시되었고, 현재 활성 상태의 술이거나 최근 비교/추천 결과 목록에 포함된 술이 아닐 때(즉, 완전히 다른 술로 전환할 때)만 독립 검색으로 라우팅
        is_context_switch = True
        if explicit_titles:
            target_title = explicit_titles[0]
            
            # 대화 기록(history)에 등장했던 모든 술 이름들을 추출하여 판단 범위 확장
            discussed_in_history = False
            if hasattr(session, "history") and session.history:
                for turn in session.history:
                    q_text = turn.get("q", "")
                    if target_title in q_text or any(target_title in t for t in self.find_titles_in_question(q_text)):
                        discussed_in_history = True
                        break

            is_currently_discussed = (
                target_title == session.current_title
                or (session.last_results and any(item.get("title") == target_title for item in session.last_results))
                or discussed_in_history
            )
            if is_currently_discussed:
                is_context_switch = False

        if explicit_titles and not has_current_ref and is_context_switch:
            target_title = explicit_titles[0]
            # 확장 검색 
            ref_pattern = rf"{re.escape(target_title)}\s*(?:처럼|말고|같은|외에|외의|이외의?)"
            is_referential = bool(re.search(ref_pattern, q))
            
            recipe = self.find_recipe_by_title(target_title, explicit_sources, session)
            if recipe:
                return ContextResolution(
                    is_contextual=False,
                    context_type=ContextType.RECIPE,
                    route_question=q,
                    search_question=q, # 검색어 자체는 온전히 유지하여 유사도 검색의 중심점(Semantic Anchor) 역할을 하도록 함
                    target_recipe_id=None if is_referential else recipe.get("recipe_id"),
                    target_title=recipe.get("title"),
                    target_source=recipe.get("source") or recipe.get("book_name"),
                    explicit_titles=explicit_titles,
                    explicit_sources=explicit_sources,
                    is_expansion=is_referential or is_expansion,
                )

        # 3.5. 지시대명사 기반 단일 레시피 연계 우선 판단
        if self._has_current_recipe_reference(q, session):
            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.RECIPE,
                route_question=q,
                search_question=self._with_current_recipe_context(q, session),
                target_recipe_id=session.current_recipe_id,
                target_title=session.current_title,
                target_source=session.current_source,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                is_expansion=is_expansion,
            )

        # 4. 목록 기반 스코프 질문 판단 (결과 리스트 내 재검색/필터)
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

        # 5. 기존 술 상세 연계 질문 판단
        if self._looks_like_recipe_context_question(q, session):
            target_id = session.current_recipe_id
            target_title = session.current_title
            target_source = session.current_source
            
            if explicit_titles and explicit_titles[0] != session.current_title:
                mentioned_recipe = self._resolve_mentioned_recipe(explicit_titles[0], explicit_sources, session)
                if mentioned_recipe:
                    target_id = mentioned_recipe.get("recipe_id")
                    target_title = mentioned_recipe.get("title")
                    target_source = mentioned_recipe.get("source") or mentioned_recipe.get("book_name")

            return ContextResolution(
                is_contextual=True,
                context_type=ContextType.RECIPE,
                route_question=q,
                search_question=self._with_current_recipe_context(q, session),
                target_recipe_id=target_id,
                target_title=target_title,
                target_source=target_source,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                is_expansion=is_expansion,
            )

        # 아무런 연계 규칙에도 매칭되지 않으면 클린 독립 검색 처리
        return ContextResolution(
            route_question=q, 
            search_question=q,
            explicit_titles=explicit_titles,
            explicit_sources=explicit_sources,
            is_expansion=is_expansion,
        )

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
            # 라우터가 매우 높은 확신도로 잡은 규칙 기반 인텐트는 존중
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
        for title in [context.target_title, *(context.explicit_titles or [])]:
            if title and title not in found_titles:
                found_titles.append(title)
        
        # 확장 검색(is_expansion)인 경우에는 기존의 상세 출처(source)를 머지하지 않아야 다른 출처/책을 고르는 목록으로 돌아갈 수 있음
        if not context.is_expansion:
            for source in [context.target_source, *(context.explicit_sources or [])]:
                if source and source not in found_sources:
                    found_sources.append(source)

        return RouteResult(
            intent=route.intent,
            confidence=route.confidence,
            target_title=route.target_title or context.target_title,
            target_source=None if context.is_expansion else (route.target_source or context.target_source),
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
        for title in [context.target_title, *(context.explicit_titles or [])]:
            if title and title not in titles:
                titles.append(title)
        return titles

    def context_reference_sources(self, context: ContextResolution) -> list[str]:
        sources = []
        for source in [context.target_source, *(context.explicit_sources or [])]:
            if source and source not in sources:
                sources.append(source)
        return sources

    def find_titles_in_question(self, question: str) -> list[str]:
        return self._find_matches_fast(question, self.recipe_titles, self._clean_titles)

    def find_sources_in_question(self, question: str) -> list[str]:
        return self._find_matches_fast(question, self.sources, self._clean_sources)

    def find_recipe_by_title(self, title: str, sources: list[str] | None = None, session = None) -> dict | None:
        matches = [item for item in self.recipes if item.get("title") == title]
        if not matches:
            return None
        if sources:
            source_set = set(sources)
            specific = [item for item in matches if (item.get("source") or item.get("book_name")) in source_set]
            if specific:
                return specific[0]
        
        # 만약 세션이 주어졌고 여러 매치가 있다면, 최근 대화 기록(history)에서 해당 레시피의 출처(source)가 언급되었는지 검사하여 매칭함
        if session and len(matches) > 1 and hasattr(session, "history") and session.history:
            history_text = " ".join([
                (turn.get("q") or "") + " " + (turn.get("a") or "")
                for turn in session.history
                if isinstance(turn, dict)
            ])
            for recipe in matches:
                src = recipe.get("source") or recipe.get("book_name")
                if src and src in history_text:
                    return recipe

        return matches[0] if len(matches) == 1 else None

    def get_first_recipe_by_title(self, title: str) -> dict | None:
        matches = [item for item in self.recipes if item.get("title") == title]
        return matches[0] if matches else None

    def _resolve_mentioned_recipe(self, title: str, sources: list[str] | None = None, session = None) -> dict | None:
        recipe = self.find_recipe_by_title(title, sources, session)
        if not recipe:
            recipe = self.get_first_recipe_by_title(title)
        return recipe

    def question_has_known_title(self, question: str) -> bool:
        return bool(self.find_titles_in_question(question))

    def _has_explicit_search_intent(self, q: str) -> bool:
        search_suffixes = [r"검색", r"찾아줘", r"찾아", r"알려줘", r"보여줘", r"있음", r"있어"]
        return any(re.search(s, q) for s in search_suffixes)

    def _looks_like_selection_input(self, question: str, session: SoolChatSession) -> bool:
        q = question.strip()
        if any(w in q for w in ["취소", "그만", "아니", "처음", "종료"]):
            return True
        if re.fullmatch(r"\d+", q):
            return True
        
        results_to_check = session.pending_results or session.last_results or []
        for recipe in results_to_check:
            source = recipe.get("source") or recipe.get("book_name")
            if source and source in q:
                return True
        return False

    def _is_comparison_question(self, q: str) -> bool:
        comp_markers = r"비교|차이|다른\s*점|다름|비슷|공통|보다|더|랑은|고는"
        return bool(re.search(comp_markers, q))

    #  스코어링 시스템 + 맥락 리셋 + 단문 형태소 분석 결합 패턴
    def _is_new_category_search(self, q: str) -> bool:
        category_words = ["술", "전통주", "현대주"]
        has_category = any(cw in q for cw in category_words)
        # 지시어 판별 ("이", "그", "저" 뒤에 공백 및 단어가 오는 패턴 혹은 "이거", "그거" 등)
        has_demonstrative = (
            any(re.search(rf"{p}\s*(술|레시피|중|것|거|꺼|문헌|책|출처)", q) for p in ["이", "그", "저"])
            or any(dm in q for dm in ["이거", "그거", "저거", "이 중", "그 중", "이 중에서", "그 중에서", "이것", "그것", "저것"])
        )
        return has_category and not has_demonstrative

    def _looks_like_recipe_context_question(self, question: str, session: SoolChatSession) -> bool:
        if not session.current_recipe_id:
            return False
            
        q = question.strip()
        
        # 신규 카테고리 검색/추천 의도인 경우 이전 레시피 연계 차단
        if self._is_new_category_search(q):
            return False
        # 질문이 새로운 추천/검색을 요구하는 경우 중,
        # '술'이나 '제품' 등 신규 주류 대상을 추천받으려는 경우 이전 레시피 연계 차단
        # (단, '안주 추천', '페어링 추천', '어울리는 음식 추천' 등 페어링/속성 정보의 연계는 허용)
        is_rec_verb = any(m in q for m in ["추천", "찾아", "검색", "종류", "리스트", "목록", "알려", "보여", "소개", "제시", "권해"])
        is_rec_target = any(t in q for t in ["술", "제품", "종류", "전통주", "현대주", "주류", "약주", "탁주", "소주", "청주", "증류주"])
        has_pairing_keyword = any(p in q for p in ["안주", "음식", "페어링", "요리"])
        
        if is_rec_verb and is_rec_target and not has_pairing_keyword:
            if not self._has_current_recipe_reference(q, session):
                return False
            
        q_no_space = re.sub(r"\s+", "", q)
        
        # 방어선 1: 완전히 새로운 술 이름(엔티티)이 감지되었을 때 맥락 강제 초기화
        # 단, 질문에 '들어가', '넣어', '포함', '재료' 등 재료 확인 마커가 있으면 재료명으로 해석하여 연계 구제!
        titles_in_q = self.find_titles_in_question(question)
        if titles_in_q:
            ingredient_check = r"(들어가|넣어|포함|재료|성분|쓰나|사용)"
            
            # 대화 기록(history)에 등장했던 모든 술 이름들을 추출하여 판단 범위 확장
            discussed_in_history = False
            if hasattr(session, "history") and session.history:
                for turn in session.history:
                    q_text = turn.get("q", "")
                    if titles_in_q[0] in q_text or any(titles_in_q[0] in t for t in self.find_titles_in_question(q_text)):
                        discussed_in_history = True
                        break

            is_discussed = (
                titles_in_q[0] == session.current_title
                or (session.last_results and any(item.get("title") == titles_in_q[0] for item in session.last_results))
                or discussed_in_history
            )
            if session.current_title and not is_discussed:
                if not re.search(ingredient_check, q):
                    return False
                    
            # 새로운 술 이름이 명시되었으면서 검색 의도까지 확실하다면 완전히 대화 리셋
            if self._has_explicit_search_intent(q):
                return False

        # 연속 대화 인텐트 판단용 스코어 가중치 시스템
        context_score = 0

        # 방어선 2: 강력한 지시어 마커 판별 
        strong_ref_markers = r"^(이\s*거|그\s*거|저\s*거|이\s*술|그\s*술|앞의|방금)"
        if re.search(strong_ref_markers, q):
            context_score += 15

        # 일반 지시어 마커 판별 (+3점)
        ref_markers = r"(해당|문헌|레시피|책|출처)"
        if re.search(ref_markers, q):
            context_score += 3

        # 속성 마커 판별 (+2점)
        attr_markers = r"(맛|향|도수|재료|성분|과정|방법|출처|안주|특징|비율|기간|발효|숙성|들어가|넣어|포함|쓰이|사용|걸리|걸려|시간|일|날|빚|만들|구멍떡|누룩|찹쌀|멥쌀|쌀|효모|물|온도|독|항아리|담그|종이|거품|끓이|식히|얼마나|언제)"
        has_attr = bool(re.search(attr_markers, q))
        if has_attr:
            context_score += 2

        # 독립 검색 유도 단어 감지 시 강력 감점 (-3점) (단, 기존 술에 대한 지시대명사가 있는 경우는 제외)
        # 단, 질문에 속성 마커(비율, 도수 등)가 포함된 경우는 독립 검색이 아니므로 감점하지 않음
        if (self._has_explicit_search_intent(q) or self._looks_like_new_search_question(q)) and not self._has_current_recipe_reference(q, session) and not has_attr:
            context_score -= 3

        # 도메인 세부 조정
        if self.domain == SoolDomain.MODERN:
            context_score -= 1

        # 최종 스코어 컷오프 통과 시 즉시 연계 인정
        if context_score >= 2:
            return True

        return False

    def _looks_like_result_scope_question(self, question: str, session: SoolChatSession) -> bool:
        if not session.last_results:
            return False
            
        q = question.strip()
        # 현재 활성화된 술이 있고, 다른 책/문헌/출처/레시피 등을 요구할 시 리스트 스코프 오인 차단
        if session.current_title and "다른" in q and any(k in q for k in ["책", "문헌", "출처", "레시피"]):
            return False
        # 전통주/현대주 자체를 언급하며 새로 추천/검색하는 질문은 목록 재검색이 아님
        if any(k in q for k in ["전통주", "현대주"]) and any(m in q for m in ["추천", "알려", "찾아", "검색", "종류"]):
            return False
        markers = [
            r"둘\s*중", r"이\s*중", r"그\s*중", "목록", "결과", "추천한", "위에", "앞에서", "방금", 
            "중에서", "다시", r"한\s*번\s*더", "다른", "더", "좁혀", "필터", "골라"
        ]
        if any(re.search(marker, q) for marker in markers):
            return True

        if self.question_has_known_title(question):
            return False
            
        if session.current_intent in [SoolIntent.RECOMMEND, SoolIntent.INGREDIENT_SEARCH]:
            if not self.question_has_known_title(question):
                refinement_endings = ["로", "거", "것", "꺼", "루"]
                is_refinement = any(q.endswith(e) or q.endswith(e + "요") or q.endswith(e + "로") for e in refinement_endings)
                
                if is_refinement or len(q) <= 8:
                    if any(m in q for m in ["있음", "있나", "있니", "찾아", "검색"]):
                        return False
                    
                    if self._is_new_category_search(q):
                        return False
                        
                    return True
                 
        return False

    def _looks_like_new_search_question(self, question: str) -> bool:
        q = question.strip()
        common_markers = ["추천", "알려줘", "찾아줘", "뭐 있어", "리스트", "목록", "검색", "찾아", "빼고", "제외", "없는", "안 들", "넣지", "들어간", "페어링", "술", "레시피", "종류"]
        if any(marker in q for marker in common_markers):
            # 단, "이 술", "그 술", "이 레시피" 등 지시명사가 붙은 경우는 제외
            if any(re.search(rf"{p}\s*(술|레시피)", q) for p in ["이", "그", "저"]):
                return False
            return True
        return False

    def _has_current_recipe_reference(self, question: str, session: SoolChatSession) -> bool:
        if not session.current_recipe_id:
            return False
        q = question.strip()
        markers = [r"이\s*거", r"그\s*거", "얘", r"이\s*술", r"그\s*술", r"이\s*레시피", r"그\s*레시피", "해당", r"이\s*책", r"그\s*책", r"이\s*문헌", r"그\s*문헌"]
        if any(re.search(marker, q) for marker in markers):
            return True
        # 종결어미가 yes/no 확인형 혹은 확인/반박/되묻기형(다며, 라며, 다면서, 라면서, 잖아, 대며 등)일 때도 대명사 생략형 맥락 유지로 간주
        yes_no_markers = [
            r"이야\??$", r"인가요\??$", r"임\??$", r"인가\??$", r"맞아\??$", r"맞나요\??$", 
            r"술이야\??$", r"술인가요\??$", r"술임\??$", r"나요\??$", r"가요\??$", r"하나요\??$", r"합니까\??$",
            r"다며\??$", r"라며\??$", r"다면서\??$", r"라면서\??$", r"잖아\??$", r"대며\??$"
        ]
        return any(re.search(ym, q) for ym in yes_no_markers)

    def _find_matches_fast(self, query: str, original_list: list[str], clean_map: dict[str, str]) -> list[str]:
        found = []
        
        # 질문 내 모든 등록 명사(Trie 사전)를 단 1번의 스캔으로 수집
        for end_index, (item_type, original_value) in self.automaton.iter(query):
            # 호출부에서 요청한 타겟에 부합하는 항목만 필터링
            if item_type == "TITLE" and original_list == self.recipe_titles:
                base = clean_map.get(original_value, "")
                if len(base) < 3:  # 2글자 이하 단문의 경우 무분별한 중간 글자 매칭 방어
                    pattern = rf"(?:^|\s){re.escape(base)}(?:$|\s|[은는이가을를의도만요])"
                    if not re.search(pattern, query):
                        continue
                if original_value not in found:
                    found.append(original_value)
                    
            elif item_type == "SOURCE" and original_list == self.sources:
                if original_value not in found:
                    found.append(original_value)

        # 중복 단어 포함 관계 정제 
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

    @staticmethod
    def _with_current_recipe_context(question: str, session: SoolChatSession) -> str:
        return question.strip()

    @staticmethod
    def _with_last_results_context(question: str, session: SoolChatSession) -> str:
        return question.strip()

    @staticmethod
    def _infer_followup_intent(question: str) -> str:
        q = question or ""
        if re.search(r"비교|차이|다른\s*점|어느|더|어떤\s*게|달라|다름", q):
            return SoolIntent.COMPARE
        if re.search(r"추천|비슷|좋은|어울려|페어링", q):
            return SoolIntent.RECOMMEND
        return SoolIntent.RECIPE_DETAIL

    def is_meaningless_query(self, q: str) -> bool:
        """무의미한 감탄사, 단문 대답, 온점/물음표 가득한 무의미 질문 감지"""
        cleaned = re.sub(r"[~…\.\!\?\s\^;\-_]", "", q)
        if not cleaned:
            return True
        meaningless_words = {
            "음", "어", "아", "흠", "네", "예", "응", "넵", "오", "와", "야", "저", "그", 
            "글쎄", "글쎄요", "에휴", "하하", "호호", "허허", "큭큭", "헤헤", "히히"
        }
        if re.match(r"^[ㄱ-ㅎㅏ-ㅣ]+$", cleaned):
            return True
        if cleaned in meaningless_words:
            return True
        return False

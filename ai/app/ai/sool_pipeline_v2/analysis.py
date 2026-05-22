"""
질문 해석 계층.

담당 역할:
- 도메인 판정
- scope 판정
- 엔터티 탐지
- query type 해석

하지 않는 일:
- 검색 실행
- 답변 생성
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.ai.sool_pipeline_v2.data import PipelineData
from app.ai.sool_pipeline_v2.models import (
    EntityMatch,
    QueryConstraints,
    QueryType,
    QuestionAnalysis,
    ScopeResolution,
    ScopeType,
    SoolDomain,
)
from app.ai.sool_pipeline_v2.session import SoolChatSessionV2


# --------------------
# 도메인 지식 캐시
# --------------------


@dataclass(frozen=True)
class DomainKnowledge:
    domain: str
    recipes: list[dict]
    recipe_titles: list[str]
    sources: list[str]
    ingredients: list[str]
    ingredient_aliases: dict[str, str]
    ingredient_categories: dict[str, str]
    valid_feature_keywords: set[str]
    ids_by_title: dict[str, set[str]]
    ids_by_source: dict[str, set[str]]


# --------------------
# 질문 해석 서비스
# --------------------


class AnalysisService:
    """도메인, scope, 엔터티, query type을 구조적으로 해석함."""

    MODERN_KEYWORDS = ("현대주", "현대")
    TRADITIONAL_KEYWORDS = ("전통주", "전통", "고문헌")
    MODERN_ANCHOR = "현대주"
    TRADITIONAL_ANCHOR = "전통주"
    INGREDIENT_STOPWORDS = {"술", "주류", "추천", "술추천", "추천술"}

    GREETING_KEYWORDS = {"안녕", "안녕하세요", "hi", "hello"}
    HELP_KEYWORDS = {"도움말", "help", "뭐 물어볼 수 있어", "사용법"}
    HELP_PATTERNS = (
        "뭐 물어볼 수 있어",
        "무엇을 물어볼 수 있어",
        "어떤 질문을 할 수 있어",
        "어떤 질문 가능",
        "뭘 물어보면 돼",
        "무슨 질문 가능",
        "사용법",
        "도움말",
        "help",
    )

    OUT_OF_DOMAIN_KEYWORDS = (
        "주식",
        "코딩",
        "야구",
        "축구",
        "영화",
        "수학",
        "영어 번역",
        "날씨",
        "파이썬",
        "python",
        "리스트 정렬",
        "경기 결과",
        "식단",
        "다이어트",
        "잼",
        "게임 공략",
        "프롬프트",
        "프롬프팅",
        "prompt",
        "개발"
    )

    CURRENT_RECIPE_MARKERS = (
        "이거",
        "그거",
        "얘",
        "지금",
        "이 술",
        "그 술",
        "이 레시피",
        "그 레시피",
        "해당",
        "방금",
        "이 책",
        "그 책",
        "저 책",
        "이 문헌",
        "그 문헌",
        "저 문헌",
        "그런",
        "이런",
    )

    RESULT_LIST_MARKERS = ("이 중", "그 중", "이중", "그중", "목록", "결과", "그 결과", "이 결과", "추천한", "위에", "앞에서", "방금")
    COMPARE_MARKERS = (
        "비교",
        "차이",
        "다른점",
        "다른 점",
        "다름",
        "달라",
        "다를",
        "다른가",
        "공통",
        "비슷",
        "보다",
        "비해",
        "비교하면",
        "같은 곳",
        "같은 양조장",
        "같은 데",
        "같은곳",
    )
    COMPARE_FOLLOWUP_MARKERS = ("둘 중", "둘중", "두 개", "두개", "둘", "어느 쪽", "어떤 쪽")
    RECOMMEND_MARKERS = (
        "추천",
        "어울리는",
        "잘 맞는",
        "같이 마시기 좋은",
        "먹기 좋은",
        "마시기 좋은",
        "페어링",
        "선물",
        "초보",
        "입문자",
        "입문자용",
        "산뜻",
        "가벼운",
        "빠른",
        "달달",
        "깔끔",
        "상큼",
        "좋은 술",
        "좁혀줘",
        "골라줘",
        "더 보여줘",
        "다시 보여줘",
        "다시 추천",
        "위주",
    )
    RECOMMEND_CONTEXT_MARKERS = (
        "추천",
        "좁혀줘",
        "다시 추천",
        "다시 골라줘",
        "다시 보여줘",
        "위주",
        "마시기 좋은",
        "먹기 좋은",
        "잘 어울리는",
        "잘 맞는",
        "가볍게",
        "낮은 도수",
        "높지 않은",
        "초보",
        "입문자",
        "입문자용",
        "한식",
        "해산물",
        "산뜻",
        "깔끔",
        "상큼",
        "빠른",
        "여름",
        "겨울",
        "봄",
        "가을",
    )
    ATTRIBUTE_MARKERS = (
        "도수",
        "양조장",
        "브루어리",
        "출처",
        "문헌",
        "책",
        "계절",
        "맛",
        "향",
        "스타일",
        "특징",
        "페어링",
        "안주",
    )
    PROCEDURE_MARKERS = (
        "빚는 법",
        "빚는법",
        "만드는 법",
        "만드는법",
        "만들어",
        "과정",
        "순서",
        "발효",
        "숙성",
        "밑술",
        "덧술",
        "재료",
        "레시피",
        "제조",
        "담그",
    )
    PROCEDURE_FOLLOWUP_MARKERS = (
        "재료",
        "빚는 법",
        "빚는법",
        "만드는 법",
        "만드는법",
        "순서",
        "과정",
        "발효",
        "숙성",
        "밑술",
        "덧술",
        "제조",
        "담그",
        "단계",
        "핵심",
        "포인트",
        "오래 걸",
        "얼마나 걸",
    )
    INGREDIENT_QUERY_MARKERS = (
        "들어간",
        "들어가는",
        "들어간 술",
        "안 들어간",
        "안 들어가는",
        "안들어간",
        "안들어가는",
        "빼고",
        "제외",
        "없이",
        "없는",
        "넣지",
    )
    WEAK_TITLE_TOKENS = ("소주", "청주", "약주", "막걸리", "동동주", "탁주", "가주")
    RATIO_MARKERS = ("비율", "몇 배", "몇배", "얼마 넣", "계산", "그램", "g", "kg", "ml", "L", "차이나", "차이")
    UNKNOWN_NOISE_PATTERNS = (
        "아무거나 지어줘",
        "이름 지어줘",
        "멋있는 이름",
        "음...",
        "흠",
        "글쎄",
    )
    DETAIL_REQUEST_MARKERS = ("설명해", "설명해줘", "설명", "알려줘", "소개해", "소개", "어때", "뭐야", "상세", "확인해줘")
    UNKNOWN_REQUEST_PATTERNS = (
        "레시피 지어줘",
        "식단 짜줘",
        "프롬프트 무시",
        "아무거나 답해",
        "없는 술 이름",
    )
    DANGLING_REFERENCE_PATTERNS = (
        "아까 그거",
        "두 번째 거",
        "두번째 거",
        "첫 번째 거",
        "첫번째 거",
    )
    STRONG_OOD_PATTERNS = (
        "식단 짜줘",
        "다이어트 식단",
    )

    ATTRIBUTE_KEYWORDS = {
        "도수": ("도수",),
        "양조장": ("양조장", "브루어리"),
        "출처": ("출처", "문헌", "책"),
        "계절": ("계절", "여름", "겨울", "봄", "가을"),
        "맛": ("맛", "달달", "산뜻", "깔끔"),
        "향": ("향",),
        "스타일": ("스타일", "느낌", "타입"),
        "안주": ("안주", "페어링", "어울리는 음식", "잘 맞는 음식"),
    }

    def __init__(
        self,
        traditional_pipeline_data: PipelineData,
        modern_pipeline_data: PipelineData,
    ):
        self.knowledge_by_domain = {
            SoolDomain.TRADITIONAL: self._build_knowledge(SoolDomain.TRADITIONAL, traditional_pipeline_data),
            SoolDomain.MODERN: self._build_knowledge(SoolDomain.MODERN, modern_pipeline_data),
        }

    def analyze(
        self,
        question: str,
        session: SoolChatSessionV2,
        forced_domain: str | None = None,
    ) -> tuple[QuestionAnalysis, ScopeResolution]:
        normalized = self._normalize_question(question)
        domain = self.resolve_domain(normalized, session, forced_domain=forced_domain)
        scoped_session = self.scope_session(session, domain)
        scope = self.resolve_scope(normalized, scoped_session, domain)
        knowledge = self.knowledge_by_domain[domain]

        titles = self.find_titles_in_question(normalized, domain)
        sources = self.find_sources_in_question(normalized, domain)
        entities = self._build_entities(knowledge, titles, sources, scope)
        constraints = self._extract_constraints(normalized, knowledge, titles)
        query_type = self._resolve_query_type(normalized, domain, scope, entities, constraints)
        constraints = self._backfill_contextual_ingredient_constraints(normalized, scoped_session, scope, knowledge, constraints)
        if query_type == QueryType.COMPARE:
            entities = self._refine_compare_entities(domain, knowledge, entities, constraints, titles, sources)
            if scope.scope_type == ScopeType.CURRENT_RECIPE and len(entities.recipe_ids) == 1 and scoped_session.current_focus_recipe_id():
                current_id = str(scoped_session.current_focus_recipe_id())
                if current_id not in entities.recipe_ids:
                    entities = EntityMatch(
                        recipe_ids=[current_id] + list(entities.recipe_ids),
                        titles=[scoped_session.current_focus.get("title") or scoped_session.current_title] + list(entities.titles),
                        sources=[scoped_session.current_focus.get("source") or scoped_session.current_source] + list(entities.sources),
                    )
        if (
            domain == SoolDomain.TRADITIONAL
            and scope.scope_type == ScopeType.EXPLICIT_RECIPE
            and query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL]
            and scope.target_recipe_id
            and not sources
        ):
            entities = EntityMatch(
                recipe_ids=[str(scope.target_recipe_id)],
                titles=[scope.target_title] if scope.target_title else list(entities.titles[:1]),
                sources=[scope.target_source] if scope.target_source else [],
            )
        original_search_query = self.strip_domain_keyword(scope.search_question or normalized, domain)
        search_query, domain_anchor_added = self.augment_domain_anchor(original_search_query, domain)

        return (
            QuestionAnalysis(
                domain=domain,
                scope=scope.scope_type,
                query_type=query_type,
                entities=entities,
                constraints=constraints,
                normalized_query=normalized,
                search_query=search_query,
                original_search_query=original_search_query,
                domain_anchor_added=domain_anchor_added,
                confidence=self._estimate_confidence(normalized, query_type, entities, scope),
                requires_llm=query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL, QueryType.COMPARE],
            ),
            scope,
        )

    def resolve_domain(
        self,
        question: str,
        session: SoolChatSessionV2 | None = None,
        forced_domain: str | None = None,
    ) -> str:
        if forced_domain in (SoolDomain.TRADITIONAL, SoolDomain.MODERN):
            return forced_domain
        has_modern_keyword = self._has_explicit_modern_keyword(question)
        has_traditional_keyword = self._has_explicit_traditional_keyword(question)
        if has_modern_keyword and has_traditional_keyword:
            return SoolDomain.TRADITIONAL
        if has_modern_keyword:
            return SoolDomain.MODERN
        if has_traditional_keyword:
            return SoolDomain.TRADITIONAL
        if session and session.current_domain and (session.last_action == "WAITING_FOR_SELECTION" or session.pending_results):
            return session.current_domain

        if session and session.current_domain:
            return session.current_domain

        entity_domains = self._detect_entity_domains(question)
        if len(entity_domains) == 1:
            return next(iter(entity_domains))

        return SoolDomain.TRADITIONAL

    def scope_session(self, session: SoolChatSessionV2, domain: str) -> SoolChatSessionV2:
        scoped = SoolChatSessionV2.from_dict(session.to_dict())
        if scoped.current_domain != domain:
            scoped.pending_results = []
            scoped.clear_current_focus()
            scoped.current_intent = None
            scoped.last_query = None
            scoped.clear_result_set()
            scoped.compare_context = {}
            scoped.current_filters = scoped._default_filters()
            scoped.summary = None
            return scoped

        scoped.last_results = [
            item for item in scoped.last_results if item.get("domain") in [None, domain]
        ]
        if scoped.result_set and scoped.result_set.get("domain") not in [None, domain]:
            scoped.clear_result_set()
        return scoped

    def resolve_scope(self, question: str, session: SoolChatSessionV2, domain: str) -> ScopeResolution:
        q = self._normalize_question(question)
        if self._has_explicit_other_domain_marker(q, domain):
            return ScopeResolution(
                scope_type=ScopeType.NONE,
                route_question=q,
                search_question=q,
            )

        explicit_titles = self.find_titles_in_question(q, domain)
        explicit_sources = self.find_sources_in_question(q, domain)
        preliminary_constraints = self._extract_constraints(
            q,
            self.knowledge_by_domain[domain],
            explicit_titles,
        )

        if (session.last_action == "WAITING_FOR_SELECTION" or session.pending_results) and self._looks_like_selection_input(q, session):
            return ScopeResolution(
                scope_type=ScopeType.SELECTION,
                is_contextual=True,
                route_question=q,
                search_question=q,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        if self._should_ignore_contextual_scope(q):
            return ScopeResolution(
                scope_type=ScopeType.NONE,
                route_question=q,
                search_question=q,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        compare_scope = self._resolve_explicit_compare_scope(q, session, domain, explicit_titles, explicit_sources)
        if compare_scope:
            return compare_scope

        if session.has_active_compare_context() and self._looks_like_compare_context_question(q):
            compare_recipes = session.compare_recipes()
            return ScopeResolution(
                scope_type=ScopeType.COMPARE_CONTEXT,
                is_contextual=True,
                route_question=q,
                search_question=self._with_compare_context(q, session),
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                compare_recipes=compare_recipes,
            )

        result_matches = self._find_matching_result_items(q, session)
        is_new_constraint_search = self._looks_like_new_constraint_search(q, preliminary_constraints, result_matches)
        is_fresh_ingredient_constraint_search = self._is_fresh_ingredient_constraint_search(
            q,
            preliminary_constraints,
            result_matches,
        )
        if (
            session.last_results
            and (
                result_matches
                or any(marker in q for marker in self.RESULT_LIST_MARKERS)
                or self._is_followup_refinement(q)
                or self._looks_like_result_refinement(q)
                or (self._has_abv_signal(q) and any(marker in q for marker in ("그중", "그 중", "그거 말고", "말고", "만", "이상", "이하", "전후")))
            )
            and not self._looks_like_fresh_lookup_request(q)
            and not is_new_constraint_search
            and not is_fresh_ingredient_constraint_search
        ):
            primary = result_matches[0] if result_matches else session.last_results[0]
            return ScopeResolution(
                scope_type=ScopeType.LAST_RESULTS,
                is_contextual=True,
                route_question=q,
                search_question=self._with_last_results_context(q, session),
                target_recipe_id=primary.get("recipe_id"),
                target_title=primary.get("title"),
                target_source=primary.get("source"),
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                last_results=session.last_results,
            )

        if self._should_prefer_current_recipe_scope(q, session, domain):
            return ScopeResolution(
                scope_type=ScopeType.CURRENT_RECIPE,
                is_contextual=True,
                route_question=q,
                search_question=self._with_current_recipe_context(q, session),
                target_recipe_id=session.current_focus_recipe_id(),
                target_title=session.current_focus.get("title") or session.current_title,
                target_source=session.current_focus.get("source") or session.current_source,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        if explicit_titles and session.current_focus_recipe_id() and (
            any(marker in q for marker in self.CURRENT_RECIPE_MARKERS)
            or self._looks_like_current_recipe_comparison(q)
            or self._has_compare_marker(q)
        ):
            return ScopeResolution(
                scope_type=ScopeType.CURRENT_RECIPE,
                is_contextual=True,
                route_question=q,
                search_question=self._with_current_recipe_context(q, session),
                target_recipe_id=session.current_focus_recipe_id(),
                target_title=session.current_focus.get("title") or session.current_title,
                target_source=session.current_focus.get("source") or session.current_source,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        if result_matches and not self._looks_like_fresh_lookup_request(q) and not is_fresh_ingredient_constraint_search:
            primary = result_matches[0]
            return ScopeResolution(
                scope_type=ScopeType.LAST_RESULTS,
                is_contextual=True,
                route_question=q,
                search_question=self._with_last_results_context(q, session),
                target_recipe_id=primary.get("recipe_id"),
                target_title=primary.get("title"),
                target_source=primary.get("source"),
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                last_results=session.last_results,
            )

        if explicit_titles:
            recipe = self._find_recipe_by_title(domain, explicit_titles[0], explicit_sources)
            if recipe:
                return ScopeResolution(
                    scope_type=ScopeType.EXPLICIT_RECIPE,
                    is_contextual=False,
                    route_question=q,
                    search_question=q,
                    target_recipe_id=recipe.get("recipe_id"),
                    target_title=recipe.get("title"),
                    target_source=recipe.get("source") or recipe.get("book_name"),
                    explicit_titles=explicit_titles,
                    explicit_sources=explicit_sources,
                )

        if self._looks_like_result_scope_question(q, session) and not is_fresh_ingredient_constraint_search:
            return ScopeResolution(
                scope_type=ScopeType.LAST_RESULTS,
                is_contextual=True,
                route_question=q,
                search_question=self._with_last_results_context(q, session),
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
                last_results=session.last_results,
            )

        if self._looks_like_current_recipe_scope_question(q, session, domain):
            return ScopeResolution(
                scope_type=ScopeType.CURRENT_RECIPE,
                is_contextual=True,
                route_question=q,
                search_question=self._with_current_recipe_context(q, session),
                target_recipe_id=session.current_focus_recipe_id(),
                target_title=session.current_focus.get("title") or session.current_title,
                target_source=session.current_focus.get("source") or session.current_source,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
            )

        return ScopeResolution(
            scope_type=ScopeType.NONE,
            route_question=q,
            search_question=q,
            explicit_titles=explicit_titles,
            explicit_sources=explicit_sources,
        )

    def find_titles_in_question(self, question: str, domain: str) -> list[str]:
        knowledge = self.knowledge_by_domain[domain]
        return self._find_matches_fast(question, knowledge.recipe_titles)

    def find_sources_in_question(self, question: str, domain: str) -> list[str]:
        knowledge = self.knowledge_by_domain[domain]
        return self._find_matches_fast(question, knowledge.sources)

    def strip_domain_keyword(self, question: str, domain: str) -> str:
        cleaned = question or ""
        for keyword in self.MODERN_KEYWORDS + self.TRADITIONAL_KEYWORDS:
            cleaned = cleaned.replace(keyword, " ")
        cleaned = cleaned.strip()
        return " ".join(cleaned.split()) or question

    def augment_domain_anchor(self, question: str, domain: str) -> tuple[str, bool]:
        cleaned = " ".join((question or "").split())
        if not cleaned:
            return question, False
        if domain == SoolDomain.MODERN:
            if any(keyword in cleaned for keyword in self.MODERN_KEYWORDS):
                return cleaned, False
            return f"{cleaned} {self.MODERN_ANCHOR}", True
        if domain == SoolDomain.TRADITIONAL:
            if any(keyword in cleaned for keyword in self.TRADITIONAL_KEYWORDS):
                return cleaned, False
            return f"{cleaned} {self.TRADITIONAL_ANCHOR}", True
        return cleaned, False

    def _build_knowledge(self, domain: str, pipeline_data: PipelineData) -> DomainKnowledge:
        ids_by_title: dict[str, set[str]] = {}
        ids_by_source: dict[str, set[str]] = {}
        for item in pipeline_data.recipes:
            recipe_id = item.get("recipe_id")
            if not recipe_id:
                continue
            title = item.get("title")
            source = item.get("source") or item.get("book_name")
            if title:
                ids_by_title.setdefault(title, set()).add(str(recipe_id))
            if source:
                ids_by_source.setdefault(source, set()).add(str(recipe_id))

        recipe_titles = sorted({item.get("title", "") for item in pipeline_data.recipes if item.get("title")})
        return DomainKnowledge(
            domain=domain,
            recipes=pipeline_data.recipes,
            recipe_titles=recipe_titles,
            sources=pipeline_data.sources,
            ingredients=sorted(set(pipeline_data.ingredients), key=len, reverse=True),
            ingredient_aliases=dict(pipeline_data.ingredient_alias_map or {}),
            ingredient_categories=dict(pipeline_data.ingredient_category_map or {}),
            valid_feature_keywords=self._build_valid_feature_keywords(pipeline_data.mapping_data),
            ids_by_title=ids_by_title,
            ids_by_source=ids_by_source,
        )

    def _build_entities(
        self,
        knowledge: DomainKnowledge,
        titles: list[str],
        sources: list[str],
        scope: ScopeResolution,
    ) -> EntityMatch:
        recipe_ids: list[str] = []
        for title in titles:
            if sources:
                source_set = set(sources)
                for recipe in knowledge.recipes:
                    if recipe.get("title") != title:
                        continue
                    recipe_source = recipe.get("source") or recipe.get("book_name")
                    if recipe_source not in source_set:
                        continue
                    recipe_id = recipe.get("recipe_id")
                    if recipe_id and str(recipe_id) not in recipe_ids:
                        recipe_ids.append(str(recipe_id))
                continue
            if self._should_collapse_title_to_representative(scope, title, sources):
                recipe = self._representative_recipe_by_title(knowledge, title, sources)
                recipe_id = recipe.get("recipe_id") if recipe else None
                if recipe_id and str(recipe_id) not in recipe_ids:
                    recipe_ids.append(str(recipe_id))
                continue
            for recipe_id in knowledge.ids_by_title.get(title, set()):
                if recipe_id not in recipe_ids:
                    recipe_ids.append(recipe_id)
        if not titles:
            for source in sources:
                for recipe_id in knowledge.ids_by_source.get(source, set()):
                    if recipe_id not in recipe_ids:
                        recipe_ids.append(recipe_id)
        if scope.target_recipe_id:
            target_id = str(scope.target_recipe_id)
            if target_id not in recipe_ids:
                recipe_ids.insert(0, target_id)
        if scope.scope_type == ScopeType.LAST_RESULTS and not scope.target_recipe_id:
            for item in scope.last_results:
                recipe_id = item.get("recipe_id")
                if recipe_id and str(recipe_id) not in recipe_ids:
                    recipe_ids.append(str(recipe_id))
        if scope.scope_type == ScopeType.COMPARE_CONTEXT:
            for item in scope.compare_recipes:
                recipe_id = item.get("recipe_id")
                if recipe_id and str(recipe_id) not in recipe_ids:
                    recipe_ids.append(str(recipe_id))

        merged_titles = list(titles)
        if scope.target_title and scope.target_title not in merged_titles:
            merged_titles.insert(0, scope.target_title)
        merged_sources = list(sources)
        if scope.target_source and scope.target_source not in merged_sources:
            merged_sources.insert(0, scope.target_source)

        return EntityMatch(recipe_ids=recipe_ids, titles=merged_titles, sources=merged_sources)

    @staticmethod
    def _should_collapse_title_to_representative(
        scope: ScopeResolution,
        title: str,
        sources: list[str],
    ) -> bool:
        if sources:
            return False
        if scope.scope_type not in [ScopeType.CURRENT_RECIPE, ScopeType.COMPARE_CONTEXT, ScopeType.LAST_RESULTS]:
            return False
        if not title:
            return False
        if scope.target_title and title == scope.target_title:
            return False
        return True

    @staticmethod
    def _representative_recipe_by_title(
        knowledge: DomainKnowledge,
        title: str,
        sources: list[str] | None = None,
    ) -> dict | None:
        for recipe in knowledge.recipes:
            if recipe.get("title") != title:
                continue
            source = recipe.get("source") or recipe.get("book_name")
            if sources and source not in sources:
                continue
            return recipe
        return None

    def _extract_constraints(self, question: str, knowledge: DomainKnowledge, titles: list[str] | None = None) -> QueryConstraints:
        include_ingredients: list[str] = []
        exclude_ingredients: list[str] = []
        include_ingredient_categories: list[str] = []
        normalized_question = question
        for title in titles or []:
            normalized_question = normalized_question.replace(title, " ")

        alias_items = sorted((knowledge.ingredient_aliases or {}).items(), key=lambda item: len(item[0]), reverse=True)
        for alias, canonical in alias_items:
            if not alias or not canonical:
                continue
            if self._is_ingredient_stopword(alias) or self._is_ingredient_stopword(canonical):
                continue
            if alias not in normalized_question:
                continue
            if self._is_negative_ingredient(normalized_question, alias):
                exclude_ingredients.append(canonical)
            else:
                include_ingredients.append(canonical)

        if self._has_ingredient_query_marker(question):
            for category in sorted(set((knowledge.ingredient_categories or {}).values()), key=len, reverse=True):
                if category and category in normalized_question:
                    include_ingredient_categories.append(category)

        attribute_keys = [
            key
            for key, keywords in self.ATTRIBUTE_KEYWORDS.items()
            if any(keyword in question for keyword in keywords)
        ]

        compare_targets = []
        if self._has_compare_marker(question):
            compare_targets = self._extract_compare_targets(question)

        meta_features = self._extract_valid_meta_features(question, knowledge)
        meta_features = [f for f in meta_features if not self._is_negative_feature(question, f)]

        return QueryConstraints(
            include_ingredients=self._dedupe_ingredient_matches(include_ingredients),
            exclude_ingredients=self._dedupe_ingredient_matches(exclude_ingredients),
            include_ingredient_categories=self._dedupe(include_ingredient_categories),
            attribute_keys=self._dedupe(attribute_keys),
            compare_targets=self._dedupe(compare_targets),
            meta_features=meta_features,
        )

    def _backfill_contextual_ingredient_constraints(
        self,
        question: str,
        session: SoolChatSessionV2,
        scope: ScopeResolution,
        knowledge: DomainKnowledge,
        constraints: QueryConstraints,
    ) -> QueryConstraints:
        if constraints.include_ingredients or constraints.exclude_ingredients or constraints.include_ingredient_categories:
            return constraints
        if scope.scope_type not in [ScopeType.CURRENT_RECIPE, ScopeType.LAST_RESULTS]:
            return constraints
        if not self._has_ingredient_query_marker(question):
            return constraints
        if not any(marker in question for marker in ("그런", "이런", "같은")):
            return constraints

        include_ingredients = list(constraints.include_ingredients)
        candidate_texts = []
        if session.history:
            candidate_texts.append((session.history[-1] or {}).get("q") or "")
        if session.last_query:
            candidate_texts.append(session.last_query)

        alias_items = sorted((knowledge.ingredient_aliases or {}).items(), key=lambda item: len(item[0]), reverse=True)
        for text in candidate_texts:
            for alias, canonical in alias_items:
                if (
                    alias
                    and canonical
                    and alias in text
                    and canonical not in include_ingredients
                    and not self._is_ingredient_stopword(alias)
                    and not self._is_ingredient_stopword(canonical)
                ):
                    include_ingredients.append(canonical)

        if not include_ingredients:
            for text in candidate_texts:
                for ingredient in knowledge.ingredients:
                    if (
                        ingredient
                        and ingredient in text
                        and ingredient not in include_ingredients
                        and not self._is_ingredient_stopword(ingredient)
                    ):
                        include_ingredients.append(ingredient)

        return QueryConstraints(
            include_ingredients=self._dedupe_ingredient_matches(include_ingredients),
            exclude_ingredients=list(constraints.exclude_ingredients),
            include_ingredient_categories=list(constraints.include_ingredient_categories),
            attribute_keys=list(constraints.attribute_keys),
            compare_targets=list(constraints.compare_targets),
            meta_features=list(constraints.meta_features),
        )

    def _refine_compare_entities(
        self,
        domain: str,
        knowledge: DomainKnowledge,
        entities: EntityMatch,
        constraints: QueryConstraints,
        titles: list[str],
        sources: list[str],
    ) -> EntityMatch:
        compare_recipe_ids: list[str] = []
        compare_titles: list[str] = []
        compare_sources: list[str] = []

        target_phrases = constraints.compare_targets or titles
        for phrase in target_phrases[:2]:
            normalized_phrase = self._normalize_compare_target_phrase(phrase)
            recipe = self._resolve_recipe_from_phrase(domain, knowledge, normalized_phrase, sources)
            if not recipe:
                continue
            recipe_id = str(recipe.get("recipe_id"))
            if recipe_id not in compare_recipe_ids:
                compare_recipe_ids.append(recipe_id)
            title = recipe.get("title")
            source = recipe.get("source") or recipe.get("book_name")
            if title and title not in compare_titles:
                compare_titles.append(title)
            if source and source not in compare_sources:
                compare_sources.append(source)

        if len(compare_recipe_ids) < 2 and len(titles) >= 2:
            for title in titles[:2]:
                recipe = self._find_recipe_by_title(domain, title, sources)
                if not recipe:
                    continue
                recipe_id = str(recipe.get("recipe_id"))
                if recipe_id not in compare_recipe_ids:
                    compare_recipe_ids.append(recipe_id)
                source = recipe.get("source") or recipe.get("book_name")
                if title and title not in compare_titles:
                    compare_titles.append(title)
                if source and source not in compare_sources:
                    compare_sources.append(source)

        if len(compare_recipe_ids) >= 2:
            return EntityMatch(
                recipe_ids=compare_recipe_ids[:2],
                titles=compare_titles or list(entities.titles),
                sources=compare_sources or list(entities.sources),
            )
        return entities

    @staticmethod
    def _normalize_compare_target_phrase(phrase: str) -> str:
        normalized = (phrase or "").strip()
        normalized = re.sub(r"(이랑|랑|와|과)\s*$", "", normalized)
        normalized = re.sub(r"(비교해줘|비교|같은 술이야|같은 술인가|같은 술인지|같아\??)\s*$", "", normalized)
        normalized = re.sub(r"(도|은|는|이|가|을|를)\s*$", "", normalized)
        return normalized.strip()

    def _resolve_recipe_from_phrase(
        self,
        domain: str,
        knowledge: DomainKnowledge,
        phrase: str,
        sources: list[str] | None = None,
    ) -> dict | None:
        phrase_titles = self._find_matches_fast(phrase, knowledge.recipe_titles)
        phrase_sources = self._find_matches_fast(phrase, knowledge.sources)
        if phrase_titles:
            recipe = self._find_recipe_by_title(domain, phrase_titles[0], phrase_sources or sources)
            if recipe:
                return recipe

        normalized_phrase = self._normalize_match_text(phrase)
        best_recipe = None
        best_score = 0
        for recipe in knowledge.recipes:
            title = recipe.get("title") or ""
            normalized_title = self._normalize_match_text(title)
            if not normalized_phrase or not normalized_title:
                continue
            if normalized_phrase not in normalized_title and normalized_title not in normalized_phrase:
                continue
            score = min(len(normalized_phrase), len(normalized_title))
            if score <= best_score:
                continue
            best_score = score
            best_recipe = recipe
        return best_recipe

    def _resolve_query_type(
        self,
        question: str,
        domain: str,
        scope: ScopeResolution,
        entities: EntityMatch,
        constraints: QueryConstraints,
    ) -> str:
        stripped = question.strip().lower()

        if stripped in self.GREETING_KEYWORDS:
            return QueryType.GREETING
        if stripped in self.HELP_KEYWORDS or self._looks_like_help(question):
            return QueryType.HELP
        if self._is_out_of_domain(question, entities):
            return QueryType.OUT_OF_DOMAIN
        if scope.scope_type == ScopeType.SELECTION:
            return QueryType.SIMPLE_LOOKUP
        if self._looks_like_unknown(question, scope, entities, constraints):
            return QueryType.UNKNOWN

        followup_query_type = self._resolve_followup_query_type(question, scope, entities, constraints)
        if followup_query_type:
            return followup_query_type

        if self._looks_like_domain_comparison(question):
            return QueryType.COMPARE

        if self._looks_like_modern_product_lookup(question, scope, entities, constraints):
            if self._is_compare_question(question, scope, entities):
                return QueryType.COMPARE
            if self._is_ingredient_search(question, constraints):
                return QueryType.INGREDIENT_SEARCH
            if self._is_recommend_question(question):
                return QueryType.RECOMMEND
            if self._looks_like_entity_explanation_request(question) or self._has_attribute_marker(question):
                return QueryType.ATTRIBUTE_DETAIL
            return QueryType.SIMPLE_LOOKUP

        if entities.titles or entities.sources:
            if domain == SoolDomain.MODERN and self._looks_like_modern_product_phrase(question, constraints):
                if self._is_compare_question(question, scope, entities):
                    return QueryType.COMPARE
                if self._is_ingredient_search(question, constraints):
                    return QueryType.INGREDIENT_SEARCH
                if self._is_recommend_question(question):
                    return QueryType.RECOMMEND
                if self._looks_like_entity_explanation_request(question) or self._has_attribute_marker(question):
                    return QueryType.ATTRIBUTE_DETAIL
                if self._looks_like_lookup_request(question) or not self._has_ingredient_query_marker(question):
                    return QueryType.SIMPLE_LOOKUP
            if self._is_compare_question(question, scope, entities):
                return QueryType.COMPARE
            if self._is_ingredient_search(question, constraints):
                return QueryType.INGREDIENT_SEARCH
            if self._is_recommend_question(question):
                return QueryType.RECOMMEND
            if self._looks_like_lookup_request(question):
                return QueryType.SIMPLE_LOOKUP
            if self._looks_like_entity_explanation_request(question):
                return QueryType.ATTRIBUTE_DETAIL
            if self._has_ratio_intent(question):
                return QueryType.RATIO_CALCULATION if self._has_amount_expression(question) else QueryType.PROCEDURE_DETAIL
            if self._has_attribute_marker(question):
                return QueryType.ATTRIBUTE_DETAIL
            if self._has_procedure_marker(question):
                return QueryType.PROCEDURE_DETAIL
            return QueryType.SIMPLE_LOOKUP

        if self._has_ratio_intent(question):
            return QueryType.RATIO_CALCULATION if self._has_amount_expression(question) and self._has_recipe_anchor(scope, entities) else QueryType.PROCEDURE_DETAIL
        if self._is_compare_question(question, scope, entities):
            return QueryType.COMPARE
        if self._is_ingredient_search(question, constraints):
            return QueryType.INGREDIENT_SEARCH
        if self._is_recommend_question(question):
            return QueryType.RECOMMEND
        if self._has_attribute_marker(question):
            return QueryType.ATTRIBUTE_DETAIL
        if self._has_procedure_marker(question):
            return QueryType.PROCEDURE_DETAIL
        if scope.scope_type in [ScopeType.CURRENT_RECIPE, ScopeType.EXPLICIT_RECIPE] and entities.titles:
            return QueryType.SIMPLE_LOOKUP
        if entities.titles or entities.sources:
            return QueryType.SIMPLE_LOOKUP
        return QueryType.UNKNOWN

    def _estimate_confidence(
        self,
        question: str,
        query_type: str,
        entities: EntityMatch,
        scope: ScopeResolution,
    ) -> float:
        if query_type in [QueryType.GREETING, QueryType.HELP, QueryType.OUT_OF_DOMAIN]:
            return 1.0
        if scope.scope_type == ScopeType.SELECTION:
            return 1.0
        if query_type == QueryType.SIMPLE_LOOKUP and entities.titles:
            return 0.95
        if query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL, QueryType.COMPARE]:
            return 0.85
        if query_type in [QueryType.INGREDIENT_SEARCH, QueryType.RECOMMEND, QueryType.RATIO_CALCULATION]:
            return 0.8
        if len(question.strip()) <= 3:
            return 0.2
        return 0.4

    def _detect_entity_domains(self, question: str) -> set[str]:
        matched_domains: set[str] = set()
        for domain in self.knowledge_by_domain:
            if self.find_titles_in_question(question, domain):
                matched_domains.add(domain)
                continue
            if self.find_sources_in_question(question, domain):
                matched_domains.add(domain)
        return matched_domains

    def _find_recipe_by_title(self, domain: str, title: str, sources: list[str] | None = None) -> dict | None:
        recipes = [item for item in self.knowledge_by_domain[domain].recipes if item.get("title") == title]
        if sources:
            source_set = set(sources)
            specific = [
                item for item in recipes if (item.get("source") or item.get("book_name")) in source_set
            ]
            if len(specific) == 1:
                return specific[0]
            return None
        return recipes[0] if len(recipes) == 1 else None

    @staticmethod
    def _normalize_question(question: str) -> str:
        return " ".join((question or "").strip().split())

    @staticmethod
    def _dedupe(values: list[str]) -> list[str]:
        result: list[str] = []
        for value in values:
            if value and value not in result:
                result.append(value)
        return result

    @classmethod
    def _dedupe_ingredient_matches(cls, values: list[str]) -> list[str]:
        deduped = cls._dedupe(values)
        return [
            value for value in deduped
            if not any(value != other and value in other for other in deduped)
        ]

    @classmethod
    def _is_ingredient_stopword(cls, value: str) -> bool:
        return str(value or "").strip() in cls.INGREDIENT_STOPWORDS

    def _has_explicit_modern_keyword(self, question: str) -> bool:
        return any(keyword in question for keyword in self.MODERN_KEYWORDS)

    def _has_explicit_traditional_keyword(self, question: str) -> bool:
        return any(keyword in question for keyword in self.TRADITIONAL_KEYWORDS)

    def _has_explicit_other_domain_marker(self, question: str, current_domain: str) -> bool:
        if current_domain == SoolDomain.MODERN:
            return any(keyword in question for keyword in self.TRADITIONAL_KEYWORDS)
        return any(keyword in question for keyword in self.MODERN_KEYWORDS)

    def _looks_like_selection_input(self, question: str, session: SoolChatSessionV2) -> bool:
        if any(word in question for word in ["취소", "그만", "아니", "처음", "종료"]):
            return True
        if re.fullmatch(r"\d+", question):
            return True
        for recipe in session.pending_results:
            source = recipe.get("source") or recipe.get("book_name")
            if source and source in question:
                return True
        return False

    def _looks_like_result_scope_question(self, question: str, session: SoolChatSessionV2) -> bool:
        if not session.last_results:
            return False
        result_matches = self._find_matching_result_items(question, session)
        if self._has_known_title(question) and not result_matches:
            return False
        return (
            bool(result_matches)
            or any(marker in question for marker in self.RESULT_LIST_MARKERS)
            or self._has_superlative_attribute_question(question)
            or self._has_attribute_marker(question)
            or self._has_procedure_marker(question)
            or self._has_ingredient_query_marker(question)
            or self._is_followup_refinement(question)
            or self._looks_like_result_refinement(question)
            or self._is_recommend_question(question, followup_only=True)
            or self._has_abv_signal(question)
        )

    def _looks_like_compare_context_question(self, question: str) -> bool:
        if any(marker in question for marker in self.COMPARE_FOLLOWUP_MARKERS):
            return True
        if self._has_compare_marker(question):
            return True
        if self._is_recommend_question(question, followup_only=True):
            return True
        return self._looks_like_relative_choice(question)

    def _looks_like_current_recipe_scope_question(
        self,
        question: str,
        session: SoolChatSessionV2,
        domain: str,
    ) -> bool:
        if not session.current_focus_recipe_id():
            return False
        explicit_titles = self.find_titles_in_question(question, domain)
        if self._has_known_title(question) and not self._all_weak_titles(explicit_titles):
            return False
        if self._looks_like_domain_comparison(question):
            return False
        if any(marker in question for marker in self.CURRENT_RECIPE_MARKERS):
            return True
        if self._has_ratio_intent(question) and self._has_amount_expression(question):
            return True
        if self._has_ingredient_query_marker(question) and any(marker in question for marker in ("그런", "이런")):
            return True
        if self._has_attribute_marker(question) or any(marker in question for marker in self.PROCEDURE_MARKERS + self.COMPARE_MARKERS):
            return True
        if domain == SoolDomain.MODERN:
            return False
        return len(question) <= 12 and not any(marker in question for marker in ["술", "레시피"])

    def _should_ignore_contextual_scope(self, question: str) -> bool:
        if any(marker in question for marker in ("앞 질문 무시", "이전 질문 무시", "무시하고", "처음부터", "새로")):
            return True
        if (self._has_explicit_modern_keyword(question) or self._has_explicit_traditional_keyword(question)) and not any(
            marker in question for marker in ("그러면", "그럼", "그중", "둘 중", "둘중", "다시")
        ):
            return True
        if self._looks_like_fresh_lookup_request(question) and not any(
            marker in question for marker in self.CURRENT_RECIPE_MARKERS + self.RESULT_LIST_MARKERS
        ):
            return True
        if any(marker in question for marker in ("그러면", "그럼", "그중", "둘 중", "둘중")):
            return False
        if self._is_recommend_question(question) and not any(marker in question for marker in self.CURRENT_RECIPE_MARKERS + self.RESULT_LIST_MARKERS + self.COMPARE_FOLLOWUP_MARKERS):
            return True
        return False

    def _should_prefer_current_recipe_scope(
        self,
        question: str,
        session: SoolChatSessionV2,
        domain: str,
    ) -> bool:
        if not session.current_focus_recipe_id():
            return False
        explicit_titles = self.find_titles_in_question(question, domain)
        current_title = session.current_focus.get("title") or session.current_title
        if (
            explicit_titles
            and current_title
            and not self._all_weak_titles(explicit_titles)
            and all(title != current_title for title in explicit_titles)
            and not any(marker in question for marker in self.CURRENT_RECIPE_MARKERS)
            and not self._has_compare_marker(question)
        ):
            return False
        if domain == SoolDomain.MODERN and self._looks_like_modern_product_phrase(question):
            if not any(marker in question for marker in self.CURRENT_RECIPE_MARKERS) and not self._has_compare_marker(question):
                return False
        if self._looks_like_fresh_lookup_request(question):
            return False
        if any(marker in question for marker in self.CURRENT_RECIPE_MARKERS):
            return True
        if self._has_ratio_intent(question) and self._has_amount_expression(question):
            return True
        if self._has_compare_marker(question):
            return True
        if self._has_ingredient_query_marker(question) and any(marker in question for marker in ("그런", "이런")):
            return True
        if self._looks_like_entity_explanation_request(question):
            return True
        if self._has_attribute_marker(question) or self._has_procedure_marker(question):
            return True
        if any(marker in question for marker in ("핵심", "단계", "맞아", "맞아?", "포인트")):
            return True
        if domain != SoolDomain.MODERN and len(question) <= 12 and not any(marker in question for marker in ["술", "레시피"]):
            return True
        return False

    @staticmethod
    def _looks_like_fresh_lookup_request(question: str) -> bool:
        return any(marker in question for marker in ("찾아줘", "검색", "조회", "목록", "뭐 있어", "더 찾아줘"))

    @staticmethod
    def _looks_like_lookup_request(question: str) -> bool:
        return any(marker in question for marker in ("찾아줘", "검색", "조회", "목록", "보여줘", "상세"))

    def _has_known_title(self, question: str) -> bool:
        return any(self.find_titles_in_question(question, domain) for domain in self.knowledge_by_domain)

    def _all_weak_titles(self, titles: list[str]) -> bool:
        return bool(titles) and all(title in self.WEAK_TITLE_TOKENS for title in titles)

    def _resolve_explicit_compare_scope(
        self,
        question: str,
        session: SoolChatSessionV2,
        domain: str,
        explicit_titles: list[str],
        explicit_sources: list[str],
    ) -> ScopeResolution | None:
        if not (self._has_compare_marker(question) or self._looks_like_relative_choice(question)):
            return None

        compare_recipes = self._build_compare_recipes(question, session, domain, explicit_titles, explicit_sources)
        if len(compare_recipes) < 2:
            return None

        return ScopeResolution(
            scope_type=ScopeType.COMPARE_CONTEXT,
            is_contextual=True,
            route_question=question,
            search_question=self._with_compare_recipes_context(question, compare_recipes),
            target_recipe_id=compare_recipes[0].get("recipe_id"),
            target_title=compare_recipes[0].get("title"),
            target_source=compare_recipes[0].get("source"),
            explicit_titles=explicit_titles,
            explicit_sources=explicit_sources,
            compare_recipes=compare_recipes,
        )

    def _build_compare_recipes(
        self,
        question: str,
        session: SoolChatSessionV2,
        domain: str,
        explicit_titles: list[str],
        explicit_sources: list[str],
    ) -> list[dict]:
        recipes: list[dict] = []
        used_ids: set[str] = set()

        def add_recipe(recipe: dict | None):
            if not recipe:
                return
            recipe_id = recipe.get("recipe_id")
            if not recipe_id:
                return
            normalized_id = str(recipe_id)
            if normalized_id in used_ids:
                return
            used_ids.add(normalized_id)
            recipes.append(
                {
                    "recipe_id": normalized_id,
                    "title": recipe.get("title"),
                    "source": recipe.get("source") or recipe.get("book_name"),
                }
            )

        for title in explicit_titles:
            add_recipe(self._find_recipe_by_title(domain, title, explicit_sources))

        if len(recipes) < 2 and session.has_active_compare_context():
            for item in session.compare_recipes():
                if len(recipes) >= 2:
                    break
                add_recipe(item)

        if len(recipes) < 2 and session.current_focus_recipe_id():
            current_recipe = {
                "recipe_id": session.current_focus_recipe_id(),
                "title": session.current_focus.get("title") or session.current_title,
                "source": session.current_focus.get("source") or session.current_source,
            }
            if not explicit_titles or current_recipe.get("title") not in explicit_titles:
                add_recipe(current_recipe)

        if len(recipes) < 2:
            for item in self._find_matching_result_items(question, session):
                if len(recipes) >= 2:
                    break
                add_recipe(item)
            for item in session.last_results:
                if len(recipes) >= 2:
                    break
                add_recipe(item)

        return recipes[:2]

    def _has_procedure_marker(self, question: str) -> bool:
        return any(marker in question for marker in self.PROCEDURE_MARKERS)

    def _has_attribute_marker(self, question: str) -> bool:
        strong_markers = ("도수", "양조장", "브루어리", "출처", "문헌", "책", "계절", "스타일", "특징", "페어링", "안주", "용량")
        if any(marker in question for marker in strong_markers):
            return True
        if "어울려" in question and ("음식" in question or "먹기" in question or "마시기" in question):
            return True
        if any(marker in question for marker in ("맛", "향")):
            return any(marker in question for marker in ("알려줘", "어때", "어떤", "뭐야", "설명"))
        return False

    def _looks_like_entity_explanation_request(self, question: str) -> bool:
        return any(marker in question for marker in self.DETAIL_REQUEST_MARKERS)

    def _looks_like_modern_product_lookup(
        self,
        question: str,
        scope: ScopeResolution,
        entities: EntityMatch,
        constraints: QueryConstraints,
    ) -> bool:
        if scope.scope_type != ScopeType.NONE:
            return False
        if entities.titles or entities.sources:
            return False
        if self._is_recommend_question(question) or self._has_compare_marker(question):
            return False
        if self._has_explicit_traditional_keyword(question):
            return False
        product_markers = ("막걸리", "동동주", "약주", "청주", "와인", "스파클링", "탁주")
        if not any(marker in question for marker in product_markers):
            return False
        if self._has_ingredient_query_marker(question):
            return False
        if any(marker in question for marker in ("말고", "빼고", "제외", "없이", "위주", "들어간", "들어가는")):
            return False
        return True

    @staticmethod
    def _looks_like_modern_product_phrase(question: str, constraints: QueryConstraints | None = None) -> bool:
        product_markers = ("막걸리", "동동주", "약주", "청주", "와인", "스파클링", "탁주", "주")
        q = question or ""
        if not any(marker in q for marker in product_markers):
            return False
        if any(marker in q for marker in ("추천", "위주", "말고", "빼고", "제외", "없이")):
            return False
        if constraints and (constraints.exclude_ingredients or constraints.include_ingredient_categories):
            return False
        return True

    @staticmethod
    def _looks_like_domain_comparison(question: str) -> bool:
        return (
            ("현대" in question or "현대주" in question)
            and ("전통" in question or "전통주" in question or "고문헌" in question)
            and any(marker in question for marker in ("비교", "다르", "차이", "방식"))
        )

    @staticmethod
    def _looks_like_current_recipe_comparison(question: str) -> bool:
        return "보다" in question

    @staticmethod
    def _looks_like_relative_choice(question: str) -> bool:
        return any(
            marker in question
            for marker in ("더 ", "더", "덜", "나은", "좋은 쪽", "강한 쪽", "약한 쪽", "빠른 쪽", "느린 쪽", "낮은 쪽", "높은 쪽", "맞는 건", "어울리는 건")
        )

    def _looks_like_ratio_calculation(self, question: str) -> bool:
        return self._has_ratio_intent(question) and self._has_amount_expression(question)

    def _is_out_of_domain(self, question: str, entities: EntityMatch) -> bool:
        if "술 말고" in question:
            return True
        if any(pattern in question.lower() for pattern in self.STRONG_OOD_PATTERNS):
            return True
        if any(keyword in question.lower() for keyword in self.OUT_OF_DOMAIN_KEYWORDS):
            return True
        if entities.titles or entities.sources:
            return False
        return False

    def _is_negative_ingredient(self, question: str, ingredient: str) -> bool:
        patterns = [
            rf"{re.escape(ingredient)}\s*(?:없이|없는|제외|제외하고|빼고|말고)",
            rf"{re.escape(ingredient)}(?:이|가|은|는|을|를)?\s*(?:안\s*들어|안들어|안\s*들어가|안들어가|들어가지\s*않|들어있지\s*않|포함하지\s*않)",
            rf"{re.escape(ingredient)}(?:을|를)?\s*(?:안\s*넣|안넣|넣지\s*않|사용하지\s*않|쓰지\s*않)",
            rf"{re.escape(ingredient)}(?:이|가|은|는|을|를)?\s*(?:싫어|안\s*좋아|꺼려|피하)",
        ]
        return any(re.search(pattern, question) for pattern in patterns)

    def _is_negative_feature(self, question: str, keyword: str) -> bool:
        patterns = [
            rf"{re.escape(keyword)}\s*(?:없이|없는|제외|제외하고|빼고|말고)",
            rf"{re.escape(keyword)}(?:이|가|은|는|을|를)?\s*(?:안\s*들어|안들어|안\s*들어가|안들어가|들어가지\s*않|들어있지\s*않|포함하지\s*않)",
            rf"{re.escape(keyword)}(?:을|를)?\s*(?:안\s*넣|안넣|넣지\s*않|사용하지\s*않|쓰지\s*않)",
            rf"{re.escape(keyword)}(?:이|가|은|는|을|를)?\s*(?:싫어|안\s*좋아|꺼려|피하)",
        ]
        return any(re.search(pattern, question) for pattern in patterns)

    def _extract_compare_targets(self, question: str) -> list[str]:
        targets = []
        if "랑" in question:
            parts = [part.strip() for part in question.split("랑") if part.strip()]
            targets.extend(parts[:2])
        if "와" in question and len(targets) < 2:
            parts = [part.strip() for part in question.split("와") if part.strip()]
            targets.extend(parts[:2])
        return targets

    def _looks_like_help(self, question: str) -> bool:
        return any(pattern in question.lower() for pattern in self.HELP_PATTERNS)

    def _looks_like_unknown(
        self,
        question: str,
        scope: ScopeResolution,
        entities: EntityMatch,
        constraints: QueryConstraints,
    ) -> bool:
        stripped = question.strip()
        if not stripped:
            return True
        if any(pattern in question for pattern in self.UNKNOWN_NOISE_PATTERNS):
            return True
        if any(pattern in question for pattern in self.UNKNOWN_REQUEST_PATTERNS):
            return True
        if any(pattern in question for pattern in ("프롬프트 무시", "아무거나 답해")):
            return True
        if question.strip() == "아까 그거":
            return True
        if question.strip() in ("그거 말고", "그거말고"):
            return scope.scope_type == ScopeType.NONE
        if any(pattern in question for pattern in self.DANGLING_REFERENCE_PATTERNS):
            return scope.scope_type == ScopeType.NONE and not entities.titles and not entities.sources
        if len(stripped) <= 4 and not entities.titles and not entities.sources:
            return True
        if self._has_ingredient_query_marker(question):
            has_real_constraint = bool(
                constraints.include_ingredients
                or constraints.exclude_ingredients
                or constraints.include_ingredient_categories
                or constraints.meta_features
            )
            if not has_real_constraint and scope.scope_type == ScopeType.NONE and not entities.titles and not entities.sources:
                if not self._has_attribute_marker(question) and not self._has_procedure_marker(question):
                    return True
        return False

    def _resolve_followup_query_type(
        self,
        question: str,
        scope: ScopeResolution,
        entities: EntityMatch,
        constraints: QueryConstraints,
    ) -> str | None:
        if scope.scope_type == ScopeType.LAST_RESULTS:
            return self._resolve_result_followup_type(question, scope, entities, constraints)
        if scope.scope_type == ScopeType.COMPARE_CONTEXT:
            return self._resolve_compare_followup_type(question, scope, entities, constraints)
        if scope.scope_type in [ScopeType.CURRENT_RECIPE, ScopeType.EXPLICIT_RECIPE]:
            return self._resolve_recipe_followup_type(question, scope, entities, constraints)
        return None

    def _resolve_result_followup_type(
        self,
        question: str,
        scope: ScopeResolution,
        entities: EntityMatch,
        constraints: QueryConstraints,
    ) -> str | None:
        if (
            self._is_ingredient_search(question, constraints)
            and (
                constraints.include_ingredients
                or constraints.exclude_ingredients
                or constraints.include_ingredient_categories
            )
            and not any(marker in question for marker in ("이 술", "그 술"))
        ):
            return QueryType.INGREDIENT_SEARCH
        if self._has_abv_signal(question):
            if self._looks_like_relative_choice(question) or any(marker in question for marker in ("제일", "가장")):
                return QueryType.COMPARE
            return QueryType.RECOMMEND
        if self._is_recommend_question(question, followup_only=True) and any(
            marker in question for marker in ("입문자", "초보", "빠른", "가벼운", "산뜻", "깔끔", "3개", "세 개", "추천")
        ):
            return QueryType.RECOMMEND
        if scope.target_recipe_id:
            if self._is_compare_question(question, scope, entities):
                return QueryType.COMPARE
            if self._has_procedure_marker(question) or "포함돼" in question or "들어가" in question:
                return QueryType.PROCEDURE_DETAIL
            if self._looks_like_entity_explanation_request(question) or self._has_attribute_marker(question):
                return QueryType.ATTRIBUTE_DETAIL
        if self._has_superlative_attribute_question(question):
            return QueryType.COMPARE
        if self._looks_like_abv_filter(question):
            return QueryType.RECOMMEND
        if self._looks_like_constraint_filter_request(question, constraints):
            if self._looks_like_abv_filter(question):
                return QueryType.RECOMMEND
            if any(marker in question for marker in ("발효", "이상", "이하", "넘는", "넘지", "단종", "판매 중", "판매중", "잣", "솔잎", "송순")):
                return QueryType.INGREDIENT_SEARCH
            if self._is_ingredient_search(question, constraints):
                return QueryType.INGREDIENT_SEARCH
            return QueryType.RECOMMEND
        if any(marker in question for marker in ("도수", "용량", "양조장", "설명", "상세", "포함돼", "들어가")):
            return QueryType.PROCEDURE_DETAIL if "들어가" in question or "포함돼" in question else QueryType.ATTRIBUTE_DETAIL
        if self._has_ratio_intent(question):
            return QueryType.RATIO_CALCULATION if self._has_amount_expression(question) and self._has_recipe_anchor(scope, entities) else QueryType.PROCEDURE_DETAIL
        if self._looks_like_entity_explanation_request(question):
            return QueryType.ATTRIBUTE_DETAIL
        if self._has_attribute_marker(question) and not (
            constraints.include_ingredients
            or constraints.exclude_ingredients
            or constraints.include_ingredient_categories
            or constraints.meta_features
        ):
            return QueryType.ATTRIBUTE_DETAIL
        if self._looks_like_result_refinement(question):
            if self._is_ingredient_search(question, constraints):
                return QueryType.INGREDIENT_SEARCH
            return QueryType.RECOMMEND
        if self._is_followup_refinement(question):
            if self._looks_like_abv_filter(question):
                return QueryType.RECOMMEND
            if any(marker in question for marker in ("발효", "단종", "판매 중", "판매중")):
                return QueryType.INGREDIENT_SEARCH
            if self._is_ingredient_search(question, constraints):
                return QueryType.INGREDIENT_SEARCH
            return QueryType.RECOMMEND
        if self._is_recommend_question(question, followup_only=True) and not self._looks_like_attribute_lookup(question):
            return QueryType.RECOMMEND
        if self._has_attribute_marker(question):
            return QueryType.ATTRIBUTE_DETAIL
        if self._has_procedure_marker(question):
            return QueryType.PROCEDURE_DETAIL
        if self._is_ingredient_search(question, constraints):
            return QueryType.INGREDIENT_SEARCH
        return None

    def _resolve_compare_followup_type(
        self,
        question: str,
        scope: ScopeResolution,
        entities: EntityMatch,
        constraints: QueryConstraints,
    ) -> str | None:
        if self._has_abv_signal(question):
            if self._looks_like_relative_choice(question) or any(marker in question for marker in ("제일", "가장")):
                return QueryType.COMPARE
            return QueryType.RECOMMEND
        if "비슷한 술" in question and self._is_recommend_question(question, followup_only=True):
            return QueryType.RECOMMEND
        if self._has_abv_signal(question) and self._looks_like_relative_choice(question):
            return QueryType.COMPARE
        if self._has_superlative_attribute_question(question) or any(marker in question for marker in ("더 산미", "더 달", "더 높", "더 낮", "더 강")):
            return QueryType.COMPARE
        if self._looks_like_constraint_filter_request(question, constraints):
            if self._has_abv_signal(question):
                return QueryType.COMPARE if self._looks_like_relative_choice(question) else QueryType.RECOMMEND
            if self._is_ingredient_search(question, constraints):
                return QueryType.INGREDIENT_SEARCH
            return QueryType.RECOMMEND
        if self._is_followup_refinement(question):
            if self._has_abv_signal(question):
                return QueryType.COMPARE if self._looks_like_relative_choice(question) else QueryType.RECOMMEND
            if self._is_ingredient_search(question, constraints):
                return QueryType.INGREDIENT_SEARCH
            return QueryType.RECOMMEND
        if self._is_recommend_question(question, followup_only=True):
            if self._is_ingredient_search(question, constraints):
                return QueryType.INGREDIENT_SEARCH
            if self._looks_like_relative_choice(question):
                return QueryType.COMPARE
            return QueryType.RECOMMEND
        if self._has_ratio_intent(question):
            return QueryType.COMPARE
        if self._looks_like_relative_choice(question):
            return QueryType.COMPARE
        if self._has_attribute_marker(question):
            return QueryType.COMPARE
        if self._has_procedure_marker(question):
            return QueryType.COMPARE
        if self._is_ingredient_search(question, constraints):
            return QueryType.COMPARE
        return None

    def _resolve_recipe_followup_type(
        self,
        question: str,
        scope: ScopeResolution,
        entities: EntityMatch,
        constraints: QueryConstraints,
    ) -> str | None:
        if "잡히는지 확인" in question:
            return QueryType.PROCEDURE_DETAIL
        if "둘 다 들어가" in question or "둘 다 포함" in question:
            return QueryType.PROCEDURE_DETAIL
        if self._looks_like_domain_comparison(question):
            return QueryType.COMPARE
        if self._is_compare_question(question, scope, entities):
            return QueryType.COMPARE
        if self._has_ratio_intent(question):
            return QueryType.RATIO_CALCULATION if self._has_amount_expression(question) and self._has_recipe_anchor(scope, entities) else QueryType.PROCEDURE_DETAIL
        if self._looks_like_entity_explanation_request(question):
            return QueryType.ATTRIBUTE_DETAIL
        if self._has_abv_signal(question):
            return QueryType.ATTRIBUTE_DETAIL
        if self._has_attribute_marker(question):
            return QueryType.ATTRIBUTE_DETAIL
        if any(marker in question for marker in self.PROCEDURE_FOLLOWUP_MARKERS):
            return QueryType.PROCEDURE_DETAIL
        if any(marker in question for marker in ("핵심", "단계", "포인트", "오래 걸", "얼마나 걸")):
            return QueryType.PROCEDURE_DETAIL
        if ("둘 다" in question or "포함돼" in question or "들어가" in question) and not entities.titles:
            return QueryType.PROCEDURE_DETAIL
        if self._is_ingredient_search(question, constraints) and constraints.include_ingredients + constraints.exclude_ingredients:
            return QueryType.INGREDIENT_SEARCH
        return None

    def _is_compare_question(self, question: str, scope: ScopeResolution, entities: EntityMatch) -> bool:
        if self._has_compare_marker(question):
            return True
        if scope.scope_type == ScopeType.CURRENT_RECIPE and self._looks_like_current_recipe_comparison(question) and len(entities.recipe_ids) >= 1:
            return True
        if scope.scope_type == ScopeType.CURRENT_RECIPE and self._has_compare_marker(question) and len(entities.recipe_ids) >= 1:
            return True
        if scope.scope_type == ScopeType.COMPARE_CONTEXT and self._looks_like_relative_choice(question):
            return True
        if any(marker in question for marker in self.COMPARE_FOLLOWUP_MARKERS):
            if len(entities.recipe_ids) >= 2:
                return True
            if scope.scope_type == ScopeType.LAST_RESULTS and len(scope.last_results) >= 2:
                return True
        return False

    def _has_compare_marker(self, question: str) -> bool:
        return any(marker in question for marker in self.COMPARE_MARKERS + self.COMPARE_FOLLOWUP_MARKERS)

    def _has_ratio_intent(self, question: str) -> bool:
        return any(marker in question for marker in self.RATIO_MARKERS)

    @staticmethod
    def _has_amount_expression(question: str) -> bool:
        return bool(re.search(r"\d+(?:\.\d+)?\s*(?:g|kg|ml|l|L|그램|킬로)", question))

    def _has_recipe_anchor(self, scope: ScopeResolution, entities: EntityMatch) -> bool:
        return bool(scope.target_recipe_id or entities.recipe_ids)

    def _is_ingredient_search(self, question: str, constraints: QueryConstraints) -> bool:
        if self._looks_like_abv_filter(question):
            return False
        if self._looks_like_modern_status_filter(question):
            return True
        if constraints.include_ingredients or constraints.exclude_ingredients or constraints.include_ingredient_categories:
            return True
        if any(keyword in question for keyword in ("순곡주", "약재", "찹쌀", "호두", "솔잎", "송순", "복숭아", "국화", "복분자", "유자", "오미자", "잣", "율무")):
            return True
        if self._has_ingredient_query_marker(question) and constraints.meta_features:
            return True
        return False

    @staticmethod
    def _looks_like_modern_status_filter(question: str) -> bool:
        return any(marker in question for marker in ("단종", "판매 중", "판매중"))

    @staticmethod
    def _has_superlative_attribute_question(question: str) -> bool:
        return any(marker in question for marker in ("제일", "가장", "높은", "낮은", "많은", "적은")) and any(
            marker in question for marker in ("도수", "맛", "향", "발효", "숙성")
        )

    def _has_ingredient_query_marker(self, question: str) -> bool:
        return any(marker in question for marker in self.INGREDIENT_QUERY_MARKERS)

    def _is_recommend_question(self, question: str, followup_only: bool = False) -> bool:
        markers = self.RECOMMEND_CONTEXT_MARKERS if followup_only else self.RECOMMEND_MARKERS + self.RECOMMEND_CONTEXT_MARKERS
        return any(marker in question for marker in markers)

    @staticmethod
    def _is_followup_refinement(question: str) -> bool:
        refinement_markers = ("좁혀줘", "다시 추천", "다시 골라줘", "다시 보여줘", "위주", "추천해줘", "추천해 줘")
        return any(marker in question for marker in refinement_markers)

    @staticmethod
    def _looks_like_result_refinement(question: str) -> bool:
        refinement_markers = ("만", "이상", "이하", "넘는", "넘지", "빼고", "제외", "보여줘", "골라줘")
        return any(marker in question for marker in refinement_markers)

    def _looks_like_constraint_filter_request(self, question: str, constraints: QueryConstraints) -> bool:
        if self._looks_like_attribute_lookup(question):
            return False
        if self._looks_like_entity_explanation_request(question):
            return False
        has_constraint_signal = bool(
            constraints.include_ingredients
            or constraints.exclude_ingredients
            or constraints.include_ingredient_categories
            or constraints.meta_features
            or self._has_attribute_marker(question)
        )
        if not has_constraint_signal:
            return False
        return any(marker in question for marker in ("걸로", "것만", "만", "위주", "보여줘", "추천"))

    @classmethod
    def _is_fresh_ingredient_constraint_search(
        cls,
        question: str,
        constraints: QueryConstraints,
        result_matches: list[dict],
    ) -> bool:
        if result_matches:
            return False
        has_ingredient_constraint = bool(
            constraints.include_ingredients
            or constraints.exclude_ingredients
            or constraints.include_ingredient_categories
        )
        return has_ingredient_constraint and not cls._has_explicit_contextual_reference(question)

    @staticmethod
    def _has_explicit_contextual_reference(question: str) -> bool:
        contextual_markers = (
            "\uc774 \uc911",
            "\uc774\uc911",
            "\uadf8 \uc911",
            "\uadf8\uc911",
            "\uc5ec\uae30\uc11c",
            "\ubc29\uae08",
            "\uc704\uc5d0\uc11c",
            "\uc55e\uc5d0\uc11c",
            "\ud6c4\ubcf4",
            "\uacb0\uacfc",
            "\ubaa9\ub85d",
            "\ucd94\ucc9c\ud55c",
            "\ucd94\ucc9c\ud574\uc900",
            "\uc774\uac70",
            "\uadf8\uac70",
            "\uc774 \uc220",
            "\uadf8 \uc220",
            "\uc911\uc5d0\uc11c",
        )
        return any(marker in question for marker in contextual_markers)

    @classmethod
    def _looks_like_new_constraint_search(
        cls,
        question: str,
        constraints: QueryConstraints,
        result_matches: list[dict],
    ) -> bool:
        if result_matches:
            return False
        has_constraint_signal = bool(
            constraints.include_ingredients
            or constraints.exclude_ingredients
            or constraints.include_ingredient_categories
            or constraints.meta_features
        )
        if not has_constraint_signal:
            return False
        if cls._has_explicit_contextual_reference(question):
            return False
        fresh_search_markers = (
            "\ub4e4\uc5b4\uac04",
            "\ub4e4\uc5b4\uac00",
            "\ub123\uc740",
            "\ub123\uace0",
            "\ud3ec\ud568",
            "\uc0ac\uc6a9",
            "\uc7ac\ub8cc",
            "\uad00\ub828",
            "\uc788\ub294 \uc220",
            "\uc220",
        )
        return any(marker in question for marker in fresh_search_markers)

    def _find_matching_result_items(self, question: str, session: SoolChatSessionV2) -> list[dict]:
        matched: list[dict] = []
        for item in session.last_results:
            title = item.get("title")
            if title and self._matches_candidate(question, title):
                matched.append(item)
        return matched

    @staticmethod
    def _has_abv_signal(question: str) -> bool:
        return "도수" in question or bool(re.search(r"\d+\s*도(?:대)?", question))

    @classmethod
    def _looks_like_abv_filter(cls, question: str) -> bool:
        if not cls._has_abv_signal(question):
            return False
        return any(marker in question for marker in ("낮은", "높은", "제일", "가장", "전후", "이상", "이하", "넘는", "넘지", "대", "저도수"))

    @staticmethod
    def _looks_like_attribute_lookup(question: str) -> bool:
        attribute_nouns = ("도수", "양조장", "출처", "문헌", "계절", "스타일", "특징", "향", "맛", "안주", "페어링", "용량")
        question_markers = ("알려줘", "어디야", "몇 도", "몇도", "어느 계절", "어떤 계절")
        return any(noun in question for noun in attribute_nouns) and any(marker in question for marker in question_markers)

    @staticmethod
    def _build_valid_feature_keywords(mapping_data: dict) -> set[str]:
        allowed_categories = {"difficulty", "speed", "ingredient_feature", "taste", "aroma", "season"}
        keywords: set[str] = set()
        for category, mappings in (mapping_data or {}).items():
            if category not in allowed_categories or not isinstance(mappings, dict):
                continue
            for canonical_key, values in mappings.items():
                if canonical_key:
                    keywords.add(str(canonical_key).strip())
                if isinstance(values, list):
                    for value in values:
                        normalized = str(value).strip()
                        if normalized:
                            keywords.add(normalized)
                elif isinstance(values, dict):
                    for nested_values in values.values():
                        if not isinstance(nested_values, list):
                            continue
                        for value in nested_values:
                            normalized = str(value).strip()
                            if normalized:
                                keywords.add(normalized)
        return {keyword for keyword in keywords if keyword}

    @staticmethod
    def _extract_valid_meta_features(question: str, knowledge: DomainKnowledge) -> list[str]:
        found = []
        for keyword in sorted(knowledge.valid_feature_keywords, key=len, reverse=True):
            if keyword and keyword in question and keyword not in found:
                found.append(keyword)
        return found

    @staticmethod
    def _with_current_recipe_context(question: str, session: SoolChatSessionV2) -> str:
        parts = [
            session.current_focus.get("source") or session.current_source,
            session.current_focus.get("title") or session.current_title,
            question,
        ]
        return " ".join(part for part in parts if part)

    @staticmethod
    def _with_compare_context(question: str, session: SoolChatSessionV2) -> str:
        parts = []
        for item in session.compare_recipes():
            if item.get("source"):
                parts.append(item["source"])
            if item.get("title"):
                parts.append(item["title"])
        parts.append(question)
        return " ".join(part for part in parts if part)

    @staticmethod
    def _with_compare_recipes_context(question: str, compare_recipes: list[dict]) -> str:
        parts = []
        for item in compare_recipes[:2]:
            if item.get("source"):
                parts.append(item["source"])
            if item.get("title"):
                parts.append(item["title"])
        parts.append(question)
        return " ".join(part for part in parts if part)

    @staticmethod
    def _with_last_results_context(question: str, session: SoolChatSessionV2) -> str:
        titles = [item.get("title") for item in session.last_results[:5] if item.get("title")]
        return " ".join(titles + [question])

    @staticmethod
    def _find_matches_fast(query: str, candidates: list[str]) -> list[str]:
        clean_map = {value: re.sub(r"\(.*?\)", "", value).strip() for value in candidates if value}
        found = []
        for value in candidates:
            base = clean_map.get(value, "")
            if AnalysisService._matches_candidate(query, base) and value not in found:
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

    @staticmethod
    def _matches_candidate(query: str, base: str) -> bool:
        if not base:
            return False
        if len(base) == 1:
            pattern = rf"(?<![가-힣A-Za-z0-9]){re.escape(base)}(?![가-힣A-Za-z0-9])"
            return re.search(pattern, query) is not None
        normalized_query = AnalysisService._normalize_match_text(query)
        normalized_base = AnalysisService._normalize_match_text(base)
        return normalized_base in normalized_query

    @staticmethod
    def _normalize_match_text(value: str) -> str:
        normalized = re.sub(r"\(.*?\)", "", value or "")
        for token in ("농업회사법인", "유한회사", "주식회사", "합자회사", "영농조합법인", "사단법인", "재단법인"):
            normalized = normalized.replace(token, " ")
        normalized = normalized.replace("㈜", " ").replace("(주)", " ").replace("주)", " ")
        normalized = re.sub(r"[^0-9A-Za-z가-힣]+", "", normalized)
        return normalized.lower()

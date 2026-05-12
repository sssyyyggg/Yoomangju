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
    ids_by_title: dict[str, set[str]]
    ids_by_source: dict[str, set[str]]


# --------------------
# 질문 해석 서비스
# --------------------


class AnalysisService:
    """도메인, scope, 엔터티, query type을 구조적으로 해석함."""

    MODERN_KEYWORDS = ("현대주", "현대")
    TRADITIONAL_KEYWORDS = ("전통주",)

    GREETING_KEYWORDS = {"안녕", "안녕하세요", "hi", "hello"}
    HELP_KEYWORDS = {"도움말", "help", "뭐 물어볼 수 있어", "사용법"}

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
    )

    CURRENT_RECIPE_MARKERS = (
        "이거",
        "그거",
        "얘",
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
    )

    RESULT_LIST_MARKERS = ("이 중", "그 중", "목록", "결과", "추천한", "위에", "앞에서", "방금")
    COMPARE_MARKERS = ("비교", "차이", "다른점", "다른 점", "다름", "공통", "비슷")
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
        "산뜻",
        "가벼운",
        "달달",
        "깔끔",
        "상큼",
        "좋은 술",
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
        "어울려",
        "어울리",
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
    RATIO_MARKERS = ("비율", "몇 배", "몇배", "얼마 넣", "계산", "그램", "g", "kg", "ml", "L")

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

    def analyze(self, question: str, session: SoolChatSessionV2) -> tuple[QuestionAnalysis, ScopeResolution]:
        normalized = self._normalize_question(question)
        domain = self.resolve_domain(normalized, session)
        scoped_session = self.scope_session(session, domain)
        scope = self.resolve_scope(normalized, scoped_session, domain)
        knowledge = self.knowledge_by_domain[domain]

        titles = self.find_titles_in_question(normalized, domain)
        sources = self.find_sources_in_question(normalized, domain)
        entities = self._build_entities(knowledge, titles, sources, scope)
        constraints = self._extract_constraints(normalized, knowledge)
        query_type = self._resolve_query_type(normalized, scope, entities, constraints)
        search_query = self.strip_domain_keyword(scope.search_question or normalized, domain)

        return (
            QuestionAnalysis(
                domain=domain,
                scope=scope.scope_type,
                query_type=query_type,
                entities=entities,
                constraints=constraints,
                normalized_query=normalized,
                search_query=search_query,
                confidence=self._estimate_confidence(normalized, query_type, entities, scope),
                requires_llm=query_type in [QueryType.ATTRIBUTE_DETAIL, QueryType.PROCEDURE_DETAIL, QueryType.COMPARE],
            ),
            scope,
        )

    def resolve_domain(self, question: str, session: SoolChatSessionV2 | None = None) -> str:
        if self._has_explicit_modern_keyword(question):
            return SoolDomain.MODERN
        if self._has_explicit_traditional_keyword(question):
            return SoolDomain.TRADITIONAL

        entity_domains = self._detect_entity_domains(question)
        if len(entity_domains) == 1:
            return next(iter(entity_domains))

        if session and session.current_domain:
            scoped_session = self.scope_session(session, session.current_domain)
            scope = self.resolve_scope(question, scoped_session, session.current_domain)
            if scope.scope_type in [ScopeType.SELECTION, ScopeType.LAST_RESULTS, ScopeType.CURRENT_RECIPE]:
                return session.current_domain

        return SoolDomain.TRADITIONAL

    def scope_session(self, session: SoolChatSessionV2, domain: str) -> SoolChatSessionV2:
        scoped = SoolChatSessionV2.from_dict(session.to_dict())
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
            item for item in scoped.last_results if item.get("domain") in [None, domain]
        ]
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

        if session.last_action == "WAITING_FOR_SELECTION" and self._looks_like_selection_input(q, session):
            return ScopeResolution(
                scope_type=ScopeType.SELECTION,
                is_contextual=True,
                route_question=q,
                search_question=q,
                explicit_titles=explicit_titles,
                explicit_sources=explicit_sources,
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

        if self._looks_like_result_scope_question(q, session):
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
                target_recipe_id=session.current_recipe_id,
                target_title=session.current_title,
                target_source=session.current_source,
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
        keywords = self.MODERN_KEYWORDS if domain == SoolDomain.MODERN else self.TRADITIONAL_KEYWORDS
        for keyword in keywords:
            cleaned = cleaned.replace(keyword, " ")
        cleaned = cleaned.strip()
        return " ".join(cleaned.split()) or question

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
            for recipe_id in knowledge.ids_by_title.get(title, set()):
                if recipe_id not in recipe_ids:
                    recipe_ids.append(recipe_id)
        for source in sources:
            for recipe_id in knowledge.ids_by_source.get(source, set()):
                if recipe_id not in recipe_ids:
                    recipe_ids.append(recipe_id)
        if scope.target_recipe_id:
            target_id = str(scope.target_recipe_id)
            if target_id not in recipe_ids:
                recipe_ids.insert(0, target_id)

        merged_titles = list(titles)
        if scope.target_title and scope.target_title not in merged_titles:
            merged_titles.insert(0, scope.target_title)
        merged_sources = list(sources)
        if scope.target_source and scope.target_source not in merged_sources:
            merged_sources.insert(0, scope.target_source)

        return EntityMatch(recipe_ids=recipe_ids, titles=merged_titles, sources=merged_sources)

    def _extract_constraints(self, question: str, knowledge: DomainKnowledge) -> QueryConstraints:
        include_ingredients: list[str] = []
        exclude_ingredients: list[str] = []

        for ingredient in knowledge.ingredients:
            if not ingredient:
                continue
            if ingredient not in question:
                continue
            if self._is_negative_ingredient(question, ingredient):
                exclude_ingredients.append(ingredient)
            else:
                include_ingredients.append(ingredient)

        attribute_keys = [
            key
            for key, keywords in self.ATTRIBUTE_KEYWORDS.items()
            if any(keyword in question for keyword in keywords)
        ]

        compare_targets = []
        if any(marker in question for marker in self.COMPARE_MARKERS):
            compare_targets = self._extract_compare_targets(question)

        return QueryConstraints(
            include_ingredients=self._dedupe(include_ingredients),
            exclude_ingredients=self._dedupe(exclude_ingredients),
            attribute_keys=self._dedupe(attribute_keys),
            compare_targets=self._dedupe(compare_targets),
            meta_features=[],
        )

    def _resolve_query_type(
        self,
        question: str,
        scope: ScopeResolution,
        entities: EntityMatch,
        constraints: QueryConstraints,
    ) -> str:
        stripped = question.strip().lower()

        if stripped in self.GREETING_KEYWORDS:
            return QueryType.GREETING
        if stripped in self.HELP_KEYWORDS:
            return QueryType.HELP
        if self._is_out_of_domain(question, entities):
            return QueryType.OUT_OF_DOMAIN
        if any(marker in question for marker in self.COMPARE_MARKERS) and len(entities.titles) >= 1:
            return QueryType.COMPARE
        if self._looks_like_ratio_calculation(question):
            return QueryType.RATIO_CALCULATION
        if constraints.include_ingredients or constraints.exclude_ingredients or any(marker in question for marker in self.INGREDIENT_QUERY_MARKERS):
            return QueryType.INGREDIENT_SEARCH
        if self._has_procedure_marker(question):
            return QueryType.PROCEDURE_DETAIL
        if self._has_attribute_marker(question):
            return QueryType.ATTRIBUTE_DETAIL
        if any(marker in question for marker in self.RECOMMEND_MARKERS):
            return QueryType.RECOMMEND
        if scope.scope_type == ScopeType.SELECTION:
            return QueryType.SIMPLE_LOOKUP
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
        if self._has_known_title(question):
            return False
        return any(marker in question for marker in self.RESULT_LIST_MARKERS)

    def _looks_like_current_recipe_scope_question(
        self,
        question: str,
        session: SoolChatSessionV2,
        domain: str,
    ) -> bool:
        if not session.current_recipe_id:
            return False
        if self._has_known_title(question):
            return False
        if any(marker in question for marker in self.CURRENT_RECIPE_MARKERS):
            return True
        if any(marker in question for marker in self.ATTRIBUTE_MARKERS + self.PROCEDURE_MARKERS + self.COMPARE_MARKERS):
            return True
        if domain == SoolDomain.MODERN:
            return False
        return len(question) <= 12 and not any(marker in question for marker in ["술", "레시피"])

    def _has_known_title(self, question: str) -> bool:
        return any(self.find_titles_in_question(question, domain) for domain in self.knowledge_by_domain)

    def _has_procedure_marker(self, question: str) -> bool:
        return any(marker in question for marker in self.PROCEDURE_MARKERS)

    def _has_attribute_marker(self, question: str) -> bool:
        return any(marker in question for marker in self.ATTRIBUTE_MARKERS)

    def _looks_like_ratio_calculation(self, question: str) -> bool:
        has_ratio_word = any(marker in question for marker in self.RATIO_MARKERS)
        has_amount = bool(re.search(r"\d+(?:\.\d+)?\s*(?:g|kg|ml|l|L|그램|킬로)", question))
        return has_ratio_word and has_amount

    def _is_out_of_domain(self, question: str, entities: EntityMatch) -> bool:
        if entities.titles or entities.sources:
            return False
        return any(keyword in question.lower() for keyword in self.OUT_OF_DOMAIN_KEYWORDS)

    def _is_negative_ingredient(self, question: str, ingredient: str) -> bool:
        patterns = [
            rf"{re.escape(ingredient)}\s*(?:없이|제외|빼고|말고)",
            rf"{re.escape(ingredient)}(?:이|가|을|를)?\s*(?:안\s*들어|안들어|들어가지\s*않)",
            rf"{re.escape(ingredient)}(?:을|를)?\s*(?:안\s*넣|안넣|넣지\s*않)",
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

    @staticmethod
    def _with_current_recipe_context(question: str, session: SoolChatSessionV2) -> str:
        parts = [session.current_source, session.current_title, question]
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
        return base in query

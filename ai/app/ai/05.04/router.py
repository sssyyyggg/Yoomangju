from dataclasses import dataclass
from typing import Optional
import re


@dataclass
class RouteResult:
    intent: str
    confidence: float
    target_title: Optional[str] = None
    target_source: Optional[str] = None
    found_titles: Optional[list] = None
    found_sources: Optional[list] = None


class SoolIntent:
    SIMPLE_LOOKUP = "SIMPLE_LOOKUP"
    RECIPE_DETAIL = "RECIPE_DETAIL"
    INGREDIENT_SEARCH = "INGREDIENT_SEARCH"
    COMPARE = "COMPARE"
    RECOMMEND = "RECOMMEND"
    FOLLOWUP = "FOLLOWUP"
    OUT_OF_DOMAIN = "OUT_OF_DOMAIN"
    UNKNOWN = "UNKNOWN"
    GREETING = "GREETING"
    HELP = "HELP"


class SoolRouter:
    def __init__(self, recipe_titles, sources, semantic_router=None):
        self.recipe_titles = [t for t in recipe_titles if t]
        self.sources = [s for s in sources if s]
        self.semantic_router = semantic_router

    def route(self, query: str, session=None):
        q = query.strip().lower()

        if session and session.last_action == "WAITING_FOR_SELECTION":
            return RouteResult(SoolIntent.FOLLOWUP, 1.0)

        if q in ["안녕", "안녕하세요", "hi", "hello"]:
            return RouteResult(SoolIntent.GREETING, 1.0)

        if q in ["도움말", "help", "뭐 할 수 있어", "사용법"]:
            return RouteResult(SoolIntent.HELP, 1.0)

        found_titles = []
        for t in self.recipe_titles:
            base_t = re.sub(r'\(.*?\)', '', t).strip()
            if base_t and base_t in query:
                if t not in found_titles:
                    found_titles.append(t)

        # 부분 일치 솎아내기 
        filtered_titles = []
        for t in found_titles:
            base_t = re.sub(r'\(.*?\)', '', t).strip()
            is_sub = False
            for other in found_titles:
                if t == other: continue
                base_other = re.sub(r'\(.*?\)', '', other).strip()
                if base_t in base_other and len(base_t) < len(base_other):
                    is_sub = True
                    break
            if not is_sub:
                filtered_titles.append(t)
        found_titles = filtered_titles

        found_sources = []
        for s in self.sources:
            base_s = re.sub(r'\(.*?\)', '', s).strip()
            if base_s and base_s in query:
                if s not in found_sources:
                    found_sources.append(s)

        # 부분 일치 솎아내기
        filtered_sources = []
        for s in found_sources:
            base_s = re.sub(r'\(.*?\)', '', s).strip()
            is_sub = False
            for other in found_sources:
                if s == other: continue
                base_other = re.sub(r'\(.*?\)', '', other).strip()
                if base_s in base_other and len(base_s) < len(base_other):
                    is_sub = True
                    break
            if not is_sub:
                filtered_sources.append(s)
        found_sources = filtered_sources

        source_bases = [re.sub(r'\(.*?\)', '', s).strip() for s in found_sources]
        actual_titles = [t for t in found_titles if re.sub(r'\(.*?\)', '', t).strip() not in source_bases]
        
        if not actual_titles:
            actual_titles = found_titles

        if self.is_out_of_domain(q, found_titles):
            return RouteResult(SoolIntent.OUT_OF_DOMAIN, 0.95, found_titles=found_titles, found_sources=found_sources)

        # [RULE ROUTER] 비용 절감을 위한 빠른 가로채기
        complex_keywords = ["차이", "비교", "다르", "추천", "어떻게", "뭐가", "특징", "이유", "뭔", "뭐임"]
        is_complex = any(k in query for k in complex_keywords)

        # 비교 질문 강제 가로채기 (시맨틱 라우터 오작동 방지)
        compare_keywords = ["비교", "차이", "다른", "다르"]
        has_compare_keyword = any(k in query for k in compare_keywords)

        if (has_compare_keyword
            or (len(actual_titles) >= 2 and is_complex)
            or (len(found_sources) >= 2 and actual_titles and is_complex)):
            return RouteResult(
                intent=SoolIntent.COMPARE,
                confidence=0.99,
                found_titles=found_titles,
                found_sources=found_sources
            )

        if len(actual_titles) == 1 and found_sources and not is_complex:
            return RouteResult(
                intent=SoolIntent.SIMPLE_LOOKUP,
                confidence=0.98,
                target_title=actual_titles[0],
                target_source=found_sources[0],
                found_titles=found_titles,
                found_sources=found_sources
            )
        
        if len(actual_titles) == 1 and len(query) < 20 and not is_complex:
            return RouteResult(
                intent=SoolIntent.SIMPLE_LOOKUP,
                confidence=0.95,
                target_title=actual_titles[0],
                target_source=found_sources[0] if found_sources else None,
                found_titles=found_titles,
                found_sources=found_sources
            )

        # SEMANTIC ROUTER 복잡한 질문이거나 룰에 안 걸리면 여기서 임베딩 
        sem_intent = SoolIntent.UNKNOWN
        confidence = 0.0
        if self.semantic_router:
            sem_result = self.semantic_router.route(query)
            sem_intent = sem_result.intent
            confidence = sem_result.confidence

        return RouteResult(
            intent=sem_intent,
            confidence=confidence,
            found_titles=found_titles,
            found_sources=found_sources
        )

    def is_out_of_domain(self, q: str, found_titles=None):
        if found_titles:
            return False

        ood_keywords = ["주식", "코딩", "날씨", "축구", "영화", "수학", "영어 번역"]
        return any(k in q for k in ood_keywords)
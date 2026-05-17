import re
import json
from pathlib import Path
from openai import OpenAI
from app.ai.sool_pipeline.session import SoolChatSession
from app.core.config import settings

class QueryAnalyzer:
    """질문을 분석하여 검색 조건(긍정/부정) 및 메타 특징을 추출하는 클래스."""

    def __init__(self, all_ingredients: list[str], mapping_data: dict = None):
        # 긴 단어 우선 매칭을 위해 정렬
        self.all_ingredients = sorted(all_ingredients, key=len, reverse=True)
        
        # 외부에서 주입받은 매핑 데이터 사용 (하드코딩 제거)
        self.mapping_data = mapping_data or {}

        self.negation_patterns = [
            # 1. 재료 없이 / 제외 / 빼고 / 말고 (쉼표, 공백, 조사 등 대응)
            r"(?P<ingredient>[가-힣A-Za-z0-9·\s,와과이랑]+)\s*(?:없이|제외|빼고|말고|제외하고|건너뛰고)",
            # 2. 재료가 안 들어간 / 들어가지 않은
            r"(?P<ingredient>[가-힣A-Za-z0-9·\s,와과이랑]+)(?:이|가)?\s*(?:안\s*들어|안들어|들어가지\s*않|들어있지\s*않)",
            # 3. 재료를 안 넣은 / 넣지 않은
            r"(?P<ingredient>[가-힣A-Za-z0-9·\s,와과이랑]+)(?:을|를)?\s*(?:안\s*넣|안넣|넣지\s*않|사용하지\s*않|쓰지\s*않)",
        ]

        # 매핑 데이터를 미리 평탄화 및 정렬하여 저장
        self.optimized_mappings = []
        if self.mapping_data:
            for category, mappings in self.mapping_data.items():
                for canonical_key, keywords in mappings.items():
                    all_syns = []
                    if isinstance(keywords, list):
                        all_syns = keywords
                    elif isinstance(keywords, dict):
                        for sub_list in keywords.values():
                            all_syns.extend(sub_list)
                    
                    if all_syns:
                        # 중복 제거 및 긴 단어 우선 정렬
                        unique_syns = list(set(all_syns))
                        sorted_syns = sorted(unique_syns, key=len, reverse=True)
                        self.optimized_mappings.append({
                            "canonical_key": canonical_key,
                            "sorted_syns": sorted_syns,
                            "all_syns": unique_syns
                        })

    def analyze(self, query: str) -> dict:
        """질문을 분석하여 긍정/부정 재료, 메타 특징 및 확장 쿼리 반환."""
        negative_ingredients = self._extract_negative(query)
        positive_ingredients = self._extract_positive(query, exclude=negative_ingredients)
        
        # 메타 특징(keys)과 검색 보강어(terms) 추출
        meta_result = self._extract_meta_features(query)

        return {
            "positive": positive_ingredients,
            "negative": negative_ingredients,
            "features": meta_result["keys"],       
            "expanded_terms": meta_result["terms"], 
            "full_analysis_query": f"{query} {meta_result['terms']}".strip()
        }

    def _extract_meta_features(self, query: str) -> dict:
        """최적화된 매핑 데이터를 기반으로 대표 키워드 및 검색어 확장용 동의어 추출."""
        found_keys = set()
        expansion_terms = set()
        
        if not self.optimized_mappings:
            return {"keys": [], "terms": ""}

        for item in self.optimized_mappings:
            # 미리 정렬된 동의어들로 매칭 체크 
            if any(kw in query for kw in item["sorted_syns"]):
                found_keys.add(item["canonical_key"])
                # 해당 카테고리의 모든 동의어를 확장 키워드로 추가
                expansion_terms.update(item["all_syns"])
        
        return {
            "keys": list(found_keys),
            "terms": " ".join(list(expansion_terms))
        }

    def _extract_negative(self, query: str) -> list[str]:
        """부정형 패턴을 분석하여 제외할 재료 목록 추출."""
        found = set()
        for pattern in self.negation_patterns:
            matches = re.finditer(pattern, query)
            for match in matches:
                raw_ing = match.group("ingredient")
                # 콤마, 슬래시, 공백, 조사 등으로 구분된 재료 분리 
                parts = [p.strip() for p in re.split(r"[,/\s]|와|과|이랑|및", raw_ing) if p.strip()]
                for part in parts:
                    for ing in self.all_ingredients:
                        if ing in part and ing.strip():
                            found.add(ing)
        return list(found)

    def _extract_positive(self, query: str, exclude: list[str] = None) -> list[str]:
        """질문에서 긍정적으로 언급된 재료 추출 (부정어 제외)."""
        exclude = exclude or []
        found = []
        query_no_space = query.replace(" ", "")
        
        for ing in self.all_ingredients:
            if not ing or ing in exclude:
                continue
            
            ing_no_space = ing.replace(" ", "")
            # 한 글자 재료는 조사와 함께 매칭하여 오매칭 방지
            if len(ing_no_space) == 1:
                if re.search(rf"{re.escape(ing)}(?:[은는이가을를도만로와과랑들넣첨섞만빚띄술]|$|\s)", query):
                    found.append(ing)
            elif ing_no_space in query_no_space:
                found.append(ing)
                
        # 중복 포함 관계 제거  
        filtered = []
        for f in found:
            if not any(f != sf and f in sf for sf in found):
                filtered.append(f)
        
        return filtered
class LLMQueryRewriter:
    def __init__(self):
        self.client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
        )
        self.model = settings.OPENAI_CHAT_MODEL

    def rewrite_unknown_query(self, question: str, session: SoolChatSession) -> str:
        """UNKNOWN 질문을 이전 대화 맥락(History)과 결합하여 명확한 RAG용 검색어로 재작성함."""
        # 최근 대화 내역 3개만 추출하여 문맥 주입
        recent_history = session.history[-6:] if session.history else []
        history_str = ""
        for msg in recent_history:
            role = "유저" if msg.get("role") == "user" else "AI"
            history_str += f"{role}: {msg.get('content')}\n"

        current_liquor = f"현재 대화 중인 술: {session.current_title} ({session.current_source})\n" if session.current_recipe_id else ""

        prompt = f"""
        당신은 전통주/현대주 검색 봇의 쿼리 정제 엔진입니다.
        사용자의 현재 질문이 모호하거나 인텐트 판단이 어려워, 이전 대화 맥락을 바탕으로 '명확한 RAG 검색어'로 재작성해야 합니다.

        [이전 대화 맥락]
        {history_str}
        {current_liquor}
        [사용자의 현재 모호한 질문]
        {question}

        규칙:
        1. 오직 검색 쿼리(키워드 또는 명확한 문장) 한 줄만 반환하세요. 부연 설명은 절대 금지합니다.
        2. 사용자가 의문형이나 가치 판단을 물었다면, 핵심 의도(예: 재료 비교, 특정 재료 포함 여부, 추천)가 드러나도록 단어를 보강하세요.
        3. 예시: "지주 알려줘" -> "지주 레시피" / "이화주보다 오래 걸려?" -> "이화주 삼해주 발효 기간 비교"

        재작성된 RAG 쿼리:"""

        try:
            res = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a precise query rewriter for liquor database retrieval."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1, # 일관된 쿼리 생성을 위해 온도를 낮춤
                max_tokens=80
            )
            rewritten = res.choices[0].message.content.strip()
            return rewritten if rewritten else question
        except Exception:
            return question # LLM 실패 시 원본 질문 보존      
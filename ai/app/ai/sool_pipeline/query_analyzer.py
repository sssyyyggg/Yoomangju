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
            # 1. 재료 없이 / 제외 / 빼고 / 말고 (쉼표, 공백, 조사 등 대응) - 전방 탐색을 통해 '들어가고', '넣고' 등 긍정 구절 침범 차단
            r"(?P<ingredient>(?:(?!들어가|넣|있|포함|추천|알려)[가-힣A-Za-z0-9·\s,와과이랑])+)\s*(?:없이|제외|빼고|말고|제외하고|건너뛰고|없는|없고|없을|없어)",
            # 2. 재료가 안 들어간 / 들어가지 않은
            r"(?P<ingredient>(?:(?!들어가|넣|있|포함|추천|알려)[가-힣A-Za-z0-9·\s,와과이랑])+)(?:이|가)?\s*(?:안\s*들어|안들어|들어가지\s*않|들어있지\s*않)",
            # 3. 재료를 안 넣은 / 넣지 않은
            r"(?P<ingredient>(?:(?!들어가|넣|있|포함|추천|알려)[가-힣A-Za-z0-9·\s,와과이랑])+)(?:을|를)?\s*(?:안\s*넣|안넣|넣지\s*않|사용하지\s*않|쓰지\s*않)",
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
                            "category": category,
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
            "full_analysis_query": f"{query} {' '.join(meta_result['terms']) if isinstance(meta_result['terms'], list) else meta_result['terms']}".strip()
        }

    def _extract_meta_features(self, query: str) -> dict:
        """최적화된 매핑 데이터를 기반으로 대표 키워드 및 검색어 확장용 동의어 추출."""
        found_keys = set()
        expansion_terms = set()
        
        if not self.optimized_mappings:
            return {"keys": [], "terms": []}

        for item in self.optimized_mappings:
            # 미리 정렬된 동의어들로 매칭 체크 
            if any(kw in query for kw in item["sorted_syns"]):
                found_keys.add(item["canonical_key"])
                
                # 'ingredient_feature' 카테고리는 단순 동의어가 아니라 해당 카테고리의 구성 재료들이므로
                # 대표 분류명(예: '곡물', '과일', '꽃')을 직접 질문한 경우가 아니라면, 다른 구성 재료들로 확장하지 않음.
                if item.get("category") == "ingredient_feature":
                    if item["canonical_key"] in query:
                        expansion_terms.update(item["all_syns"])
                    else:
                        # 질문에 포함된 구체적인 키워드만 확장어에 유지
                        matched_syns = []
                        for kw in item["sorted_syns"]:
                            if kw in query:
                                if len(kw) == 1:
                                    if re.search(rf"{re.escape(kw)}(?:[은는이가을를도만로와과랑들넣첨섞만빚띄술]|$|\s)", query):
                                        matched_syns.append(kw)
                                else:
                                    matched_syns.append(kw)
                        
                        # 중복 포함 관계 제거 (예: '찹쌀'이 매칭되었으면 '쌀'은 제외)
                        filtered_syns = []
                        for s in matched_syns:
                            if not any(s != other and s in other for other in matched_syns):
                                filtered_syns.append(s)
                                
                        expansion_terms.update(filtered_syns)
                else:
                    # 일반 동의어 관계는 모두 확장어에 포함
                    expansion_terms.update(item["all_syns"])
        
        return {
            "keys": list(found_keys),
            "terms": list(expansion_terms)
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
        # 중복 포함 관계 제거
        filtered = []
        for f in found:
            if not any(f != sf and f in sf for sf in found):
                filtered.append(f)
        return filtered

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
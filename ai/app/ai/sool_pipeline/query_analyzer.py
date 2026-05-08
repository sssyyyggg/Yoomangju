import re

class QueryAnalyzer:
    """질문을 분석하여 검색 조건(긍정/부정)을 추출하는 클래스."""

    def __init__(self, all_ingredients: list[str]):
        self.all_ingredients = sorted(all_ingredients, key=len, reverse=True)
        
        # # 부정어 패턴 보강
        # self.negation_patterns = [
        #     # 1. 재료 + 없이/제외/빼고/말고 (예: "누룩 없이", "찹쌀 제외", "멥쌀 말고")
        #     r"([가-힣\s,]+?)\s*(?:없이|제외|빼고|없는|말고|제외하고|건너뛰고|못\s*먹|안\s*먹)",

        #     # 2. 재료 + (이/가) 들어가지 않은/안 들어가는... (예: "누룩이 안 들어간", "밀가루가 들어가지 않는")
        #     r"([가-힣\s,]+?)(?:이|가)?\s*(?:들어가지\s*않|안\s*들어|안들어|들어있지\s*않)",

        #     # 3. 재료 + (을/를) 넣지 않은/안 넣는... (예: "누룩을 넣지 않은", "설탕 안넣는")
        #     r"([가-힣\s,]+?)(?:을|를)?\s*(?:넣지\s*않|안\s*넣|안넣|사용하지\s*않|쓰지\s*않)",
        # ]
        self.negation_patterns = [
            # 재료 없이 / 제외 / 빼고 / 말고
            r"(?P<ingredient>[가-힣A-Za-z0-9·]+(?:\s*,\s*[가-힣A-Za-z0-9·]+)*)\s*(?:없이|제외|빼고|말고|제외하고|건너뛰고)",

            # 재료가/이 안 들어간 / 들어가지 않은 / 들어있지 않은
            r"(?P<ingredient>[가-힣A-Za-z0-9·]+)(?:이|가)?\s*(?:안\s*들어|안들어|들어가지\s*않|들어있지\s*않)",

            # 재료를/을 안 넣은 / 넣지 않은 / 사용하지 않은 / 쓰지 않은
            r"(?P<ingredient>[가-힣A-Za-z0-9·]+)(?:을|를)?\s*(?:안\s*넣|안넣|넣지\s*않|사용하지\s*않|쓰지\s*않)",
        ]

    def analyze(self, query: str) -> dict:
        """질문을 분석하여 긍정/부정 재료 목록 반환."""
        negative_ingredients = self._extract_negative(query)
        # 부정어로 추출된 것은 긍정 대상에서 제외
        positive_ingredients = self._extract_positive(query, exclude=negative_ingredients)

        return {
            "positive": positive_ingredients,
            "negative": negative_ingredients
        }

    def _extract_negative(self, query: str) -> list[str]:
        found = set()
        for pattern in self.negation_patterns:
            matches = re.findall(pattern, query)
            for m in matches:
                # 추출된 어구 내에 실제 재료명이 있는지 확인
                # 콤마로 구분된 경우도 처리하기 위해 분할
                parts = [p.strip() for p in re.split(r"[,/]", m)]
                for part in parts:
                    for ing in self.all_ingredients:
                        if ing in part and ing.strip():
                            found.add(ing)
        return list(found)

    def _extract_positive(self, query: str, exclude: list[str] = None) -> list[str]:
        exclude = exclude or []
        found = []
        query_no_space = query.replace(" ", "")
        
        for ing in self.all_ingredients:
            if not ing or ing in exclude:
                continue
            
            ing_no_space = ing.replace(" ", "")
            if len(ing_no_space) == 1:
                # 한 글자 재료는 공백이나 조사/용언(은,는,이,가,도,만,로,들,넣 등)이 바로 붙은 경우 허용
                if re.search(rf"{re.escape(ing)}(?:[은는이가을를도만로와과랑들넣첨섞만빚띄술]|$|\s)", query):
                    found.append(ing)
            elif ing_no_space in query_no_space:
                found.append(ing)
                
        # 오매칭(예: "고구마" 매칭 시 "마"까지 매칭) 방지를 위해 하위 문자열 필터링
        filtered = []
        for f in found:
            is_sub = False
            for sf in found:
                if f != sf and f in sf:
                    is_sub = True
                    break
            if not is_sub:
                filtered.append(f)
        
        return filtered

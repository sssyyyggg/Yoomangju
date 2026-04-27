package com.ssafy.yoomang.domain.chat.service;

import lombok.Getter;
import lombok.RequiredArgsConstructor;
import java.util.regex.Pattern;

@Getter
@RequiredArgsConstructor
public enum RuleIntent {

    // 1. 비율 계산 (재료명 + 숫자 + 단위)
    RATIO_CALC(Pattern.compile(".*(누룩|멥쌀|찹쌀|물).*\\s*(\\d+(?:\\.\\d+)?)\\s*(g|kg|말|되|리터|ml).*")),

    // 2. 단순 재료 조회 ("재료", "뭐 필요", "뭐뭐", "뭐 들어가")
    INGREDIENT_INQUIRY(Pattern.compile(".*(재료|뭐 필요|뭐뭐|어떤 거|뭐 들어가).*")),

    // 3. 역검색 ("~로 만든", "~ 들어간")
    REVERSE_SEARCH(Pattern.compile(".*(로 만드는|로 빚는|들어간|들어가는).*(술|전통주).*")),

    // 4. 카테고리/시즌 검색 (계절이나 양조 방식)
    CATEGORY_SEARCH(Pattern.compile(".*(봄|여름|가을|겨울|단양주|이양주|삼양주).*")),

    // 5. 알 수 없음 (AI로 넘길 대상)
    UNKNOWN(null);

    private final Pattern pattern;

    // 사용자의 질문을 받아서 어떤 의도인지 매칭해주는 정적 메서드
    public static RuleIntent classify(String prompt) {
        for (RuleIntent intent : values()) {
            if (intent.pattern != null && intent.pattern.matcher(prompt).matches()) {
                return intent; // 매칭되는 첫 번째 의도를 반환
            }
        }
        return UNKNOWN; // 아무것도 안 맞으면 UNKNOWN
    }
}
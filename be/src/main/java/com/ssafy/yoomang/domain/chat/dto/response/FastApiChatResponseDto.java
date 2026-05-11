// 패키지: com.ssafy.yoomang.domain.chat.dto.response
package com.ssafy.yoomang.domain.chat.dto.response;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.util.List;

@Getter
@Setter
@NoArgsConstructor
public class FastApiChatResponseDto {

    private String question;
    private String answer;

    @JsonProperty("reference_recipe_ids")
    private List<String> referenceRecipeIds;

    // 2. 통신 에러(Fallback) 발생 시, 자바에서 강제로 에러 응답 객체를 만들기 위한 커스텀 생성자
    public FastApiChatResponseDto(String answer, List<String> referenceRecipeIds) {
        this.question = null; // 에러일 때는 질문 내용이 굳이 필요 없음
        this.answer = answer;
        this.referenceRecipeIds = referenceRecipeIds;
    }
}
// 패키지: com.ssafy.yoomang.domain.chat.dto.response
package com.ssafy.yoomang.domain.chat.dto.response;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.util.List;

@Getter
@NoArgsConstructor
public class FastApiChatResponseDto {

    private String question;
    private String answer;

    @JsonProperty("reference_recipe_ids")
    private List<String> referenceRecipeIds;

}
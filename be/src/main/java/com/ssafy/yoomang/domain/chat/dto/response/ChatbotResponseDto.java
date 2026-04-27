package com.ssafy.yoomang.domain.chat.dto.response;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;

import java.util.List;

@Getter
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ChatbotResponseDto {

    @JsonProperty("session_id")
    private String sessionId;

    private String answer;

    // 🌟 여러 레시피가 검색되었을 때 프론트에서 버튼/카드로 보여줄 목록
    private List<RecipeOption> recipeOptions;

    @Getter
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class RecipeOption {
        @JsonProperty("recipe_id")
        private Long recipeId;

        private String title;

        private String literature;
    }
}
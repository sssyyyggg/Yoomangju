package com.ssafy.yoomang.domain.recipe.dto.response;

import lombok.Builder;
import lombok.Getter;
import java.util.List;

@Getter
@Builder
public class ClusterResponseDto {
    private List<SimilarRecipeDto> result;

    @Getter
    @Builder
    public static class SimilarRecipeDto {
        private String recipe_id;
        private String title;
        private Double score;
        private List<String> matched_items;
        private List<String> missing_items;
    }
}
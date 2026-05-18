package com.ssafy.yoomang.domain.recipe.dto.response;

import lombok.Builder;
import lombok.Getter;

import java.util.List;

@Getter
@Builder
public class RecipeDetailResponseDto {
    private Long recipeId;
    private String mappingKey;
    private String title;
    private String categoryType;
    private String categoryGrain;
    private String categoryMash;
    private String season;
    private String era;
    private String country;
    private String region;

    private List<LiteratureInfo> literatures;

    @Getter
    @Builder
    public static class LiteratureInfo {
        private Long id;
        private String title;
        private String author;
        private Integer writeAt;
        private String memo;
    }

    private String trsText;
    private String speed;

    private List<IngredientInfo> ingredients;

    @Getter
    @Builder
    public static class IngredientInfo {
        private String name;
        private Integer amount;
        private String unit;
        private String note;
    }
}
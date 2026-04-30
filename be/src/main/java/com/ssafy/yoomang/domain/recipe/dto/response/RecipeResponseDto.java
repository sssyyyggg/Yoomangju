package com.ssafy.yoomang.domain.recipe.dto.response;

import lombok.Builder;
import lombok.Getter;

import java.util.List;

@Getter
@Builder
public class RecipeResponseDto {
    private Long recipeId;
    private String mappingKey;    // MongoDB에서 레시피 상세 과정 찾을 때 쓸 키
    private String title;         // 술 이름
    private String categoryType;  // 주종 (예: 탁주, 약주 등)
    private String categoryGrain; // 곡물 종류
    private String categoryMash;  // 덧술 횟수 등
    private String season;        // 추천 계절
    private List<LiteratureResponseDto> literatureTitles;
}
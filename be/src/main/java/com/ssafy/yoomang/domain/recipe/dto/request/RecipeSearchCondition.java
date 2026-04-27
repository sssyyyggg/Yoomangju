package com.ssafy.yoomang.domain.recipe.dto.request;

import jakarta.validation.constraints.NotBlank;
import lombok.Getter;
import lombok.Setter;

@Getter
@Setter
public class RecipeSearchCondition {

    @NotBlank(message = "검색어는 필수입니다.")
    private String keyword;

    private String categoryType;  // category_type
    private String categoryGrain; // category_grain
    private String categoryMash;  // category_mash
//    private String era;
//    private String country;
//    private String region;
    private String season;
    private Long literatureId;
}
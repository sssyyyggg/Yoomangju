package com.ssafy.yoomang.domain.recipe.entity;

import lombok.*;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;
import org.springframework.data.mongodb.core.mapping.Field;
import java.util.List; // 🌟 추가

@Getter
@Setter
@Document(collection = "recipe")
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class MongoRecipe {
    @Id
    private String id;

    @Field("recipe_id")
    private String mappingKey;

    private String title;

    private String source;

    @Field("raw_text.trs_text")
    private String trsText;

    @Field("raw_text.index_text")
    private String indexText;

    @Field("search_meta.speed")
    private String speed;

    @Field("search_meta.ingredient_names")
    private List<String> ingredientNames;

    @Field("search_meta.categories")
    private List<String> categories; // 발효주, 약용주 등 카테고리 정보

    @Field("search_meta.facets.category_grain")
    private String categoryGrain;

    // ==========================================
    // 여기 아래부터 군집 필드
    // ==========================================
    @Field("similar_recipes")
    private List<SimilarRecipe> similarRecipes;

    @Getter
    @Setter
    @NoArgsConstructor(access = AccessLevel.PROTECTED)
    public static class SimilarRecipe {
        @Field("target_id")
        private String targetId;

        @Field("target_title")
        private String targetTitle;

        private Double score;

        @Field("matched_items")
        private List<String> matchedItems;

        @Field("missing_items")
        private List<String> missingItems;
    }

    // ==========================================
    // 원본 레시피 배합비 계산을 위한 Process 매핑
    // ==========================================
    private List<ProcessStep> process;

    @Getter
    @Setter
    @NoArgsConstructor(access = AccessLevel.PROTECTED)
    public static class ProcessStep {
        @Field("step_no")
        private Integer stepNo;

        private String stage;

        private List<String> actions;

        // 핵심: 레시피 단계별 재료 목록
        private List<IngredientDetail> ingredients;

        @Field("day_no")
        private Integer dayNo;
    }

    @Getter
    @Setter
    @NoArgsConstructor(access = AccessLevel.PROTECTED)
    public static class IngredientDetail {
        private String name;
        private Double amount; // JSON의 15000, 9000 같은 숫자가 여기에 담깁니다.
        private String unit;   // "g", "ml" 등
        private String form;   // "가루누룩" 등
    }

    // ... 기존 코드들 ...

    // 파이썬 스크립트로 추가한 시뮬레이션 메타데이터 3종 세트 추가
    @Field("isSimulatable")
    private Boolean isSimulatable;

    @Field("isWaterInferred")
    private Boolean isWaterInferred;

    @Field("inferredWaterAmount")
    private Double inferredWaterAmount;
}
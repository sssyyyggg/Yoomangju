package com.ssafy.yoomang.domain.recipe.entity;

import lombok.Getter;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;
import org.springframework.data.mongodb.core.mapping.Field;
import java.util.List;

@Getter
@Document(collection = "recipes") // 실제 몽고DB 컬렉션 이름
public class RecipeDocument {

    @Id
    private String id; // ObjectId (예: 69f1535af1477e7a0b29eba6)

    @Field("recipe_id")
    private String recipeId; // 예: "R_E73B11A0"

    private String title;

    @Field("source_id")
    private String sourceId;

    @Field("source_name")
    private String sourceName;

    private String era;
    private String country;

    @Field("raw_text")
    private RawText rawText;

    @Field("ingredient_ids")
    private List<String> ingredientIds;

    // 🌟 메타데이터 3종류 (JSON 구조 반영)
    @Field("search_meta")
    private SearchMeta searchMeta;

    @Field("detail_meta")
    private DetailMeta detailMeta;

    @Field("ai_meta")
    private AiMeta aiMeta;

    // 🌟 공정 데이터
    private List<ProcessStep> process;

    // 🌟 파이썬이 만들어준 추천 군집 데이터!
    @Field("similar_recipes")
    private List<SimilarRecipe> similarRecipes;


    // ==========================================
    // ⬇️ 내부 정적 클래스 (JSON 객체 매핑용 DTO들)
    // ==========================================

    @Getter
    public static class RawText {
        @Field("trs_text")
        private String trsText;

        @Field("index_text")
        private String indexText;
    }

    @Getter
    public static class SearchMeta {
        private List<String> categories;
        private Facets facets;

        @Field("ingredient_names")
        private List<String> ingredientNames;

        private String speed;
    }

    @Getter
    public static class Facets {
        @Field("category_type")
        private String categoryType;

        @Field("category_grain")
        private String categoryGrain;

        @Field("category_mash")
        private String categoryMash;

        private String speed;
    }

    @Getter
    public static class DetailMeta {
        @Field("original_title")
        private String originalTitle;

        @Field("original_source")
        private String originalSource;
    }

    @Getter
    public static class AiMeta {
        @Field("ingredients_generated")
        private Boolean ingredientsGenerated;

        @Field("process_generated")
        private Boolean processGenerated;

        @Field("last_pipeline_run")
        private String lastPipelineRun;
    }

    @Getter
    public static class ProcessStep {
        @Field("step_no")
        private Integer stepNo;

        private String stage;

        private List<String> actions;

        private List<IngredientDetail> ingredients;

        private Conditions conditions;

        @Field("day_no")
        private Integer dayNo;
    }

    @Getter
    public static class IngredientDetail {
        private String name;
        private Double amount;
        private String unit;
        private String form;
    }

    @Getter
    public static class Conditions {
        @Field("fermentation_days")
        private Integer fermentationDays;

        @Field("fermentation_days_min")
        private Integer fermentationDaysMin;

        @Field("fermentation_days_max")
        private Integer fermentationDaysMax;
    }

    @Getter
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
}
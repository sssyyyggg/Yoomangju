package com.ssafy.yoomang.domain.recipe.entity;

import lombok.*;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;
import org.springframework.data.mongodb.core.mapping.Field;
import java.util.List; // 🌟 추가

@Getter
@Document(collection = "recipes")
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class MongoRecipe {
    @Id
    private String id;

    @Field("recipe_id")
    private String mappingKey;

    @Field("raw_text.trs_text")
    private String trsText;

    @Field("search_meta.speed")
    private String speed;

    // ==========================================
    // 🌟 여기 아래부터 새로 추가되는 군집 필드입니다!
    // ==========================================
    @Field("similar_recipes")
    private List<SimilarRecipe> similarRecipes;

    @Getter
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
}
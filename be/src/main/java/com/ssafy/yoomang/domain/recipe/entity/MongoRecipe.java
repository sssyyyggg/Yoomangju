package com.ssafy.yoomang.domain.recipe.entity;

import lombok.*;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;
import org.springframework.data.mongodb.core.mapping.Field;

@Getter
@Document(collection = "recipes")
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class MongoRecipe {
    @Id
    private String id;

    // 🌟 MySQL의 mappingKey가 몽고DB에서는 recipe_id입니다.
    @Field("recipe_id")
    private String mappingKey;

    // 🌟 trs_text는 raw_text 객체 안에 있습니다. (점 표기법 사용)
    @Field("raw_text.trs_text")
    private String trsText;

    // 🌟 speed는 search_meta 객체 안에 있습니다.
    @Field("search_meta.speed")
    private String speed;
}
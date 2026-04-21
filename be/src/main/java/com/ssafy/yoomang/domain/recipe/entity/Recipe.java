package com.ssafy.yoomang.domain.recipe.entity;

import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "recipes")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Recipe {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "recipe_id")
    private Long id;

    // MongoDB의 _id (문자열 타입, 예: "V3_GHGD_026")와 연결되는 핵심 키!
    @Column(name = "mapping_key", unique = true, nullable = false)
    private String mappingKey;

    private String title;

    @Column(name = "category_type")
    private String categoryType;

    @Column(name = "category_grain")
    private String categoryGrain;

    @Column(name = "category_mash")
    private String categoryMash;

    private String season;
}
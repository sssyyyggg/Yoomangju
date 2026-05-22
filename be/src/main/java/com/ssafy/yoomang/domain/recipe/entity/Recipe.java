package com.ssafy.yoomang.domain.recipe.entity;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "recipes")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Recipe {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "recipe_id")
    private Long id;

    @Column(name = "mapping_key", unique = true, nullable = false)
    private String mappingKey; // R_45AC437C

    @Column(name = "title")
    private String title;

    @Column(name = "category_type")
    private String categoryType;

    @Column(name = "category_grain")
    private String categoryGrain;

    @Column(name = "category_mash")
    private String categoryMash;

    @Column(name = "season")
    private String season; // "봄,여름"

    @Column(name = "era")
    private String era;

    @Column(name = "country")
    private String country;

    @Column(name = "region")
    private String region;

    @OneToMany(mappedBy = "recipe", fetch = FetchType.LAZY)
    private List<Source> sources = new ArrayList<>();

    @OneToMany(mappedBy = "recipe", fetch = FetchType.LAZY)
    private List<RecipeIngredient> recipeIngredients = new ArrayList<>();
}
package com.ssafy.yoomang.domain.recipe.service;

import com.ssafy.yoomang.domain.recipe.dto.RecipeResponseDto;
import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import com.ssafy.yoomang.domain.recipe.repository.RecipeRepository;
import com.ssafy.yoomang.global.exception.CustomException;
import com.ssafy.yoomang.global.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class RecipeService {

    private final RecipeRepository recipeRepository;

    // 1. 전체 레시피 목록 조회
    public List<RecipeResponseDto> getAllRecipes() {
        List<Recipe> recipes = recipeRepository.findAll();

        return recipes.stream()
                .map(recipe -> RecipeResponseDto.builder()
                        .recipeId(recipe.getId())
                        .mappingKey(recipe.getMappingKey())
                        .title(recipe.getTitle())
                        .categoryType(recipe.getCategoryType())
                        .categoryGrain(recipe.getCategoryGrain())
                        .categoryMash(recipe.getCategoryMash())
                        .season(recipe.getSeason())
                        .build())
                .collect(Collectors.toList());
    }

    // 2. 레시피 상세 조회
    public RecipeResponseDto getRecipeDetail(Long recipeId) {
        Recipe recipe = recipeRepository.findById(recipeId)
                .orElseThrow(() -> new CustomException(ErrorCode.RECIPE_NOT_FOUND));

        return RecipeResponseDto.builder()
                .recipeId(recipe.getId())
                .mappingKey(recipe.getMappingKey())
                .title(recipe.getTitle())
                .categoryType(recipe.getCategoryType())
                .categoryGrain(recipe.getCategoryGrain())
                .categoryMash(recipe.getCategoryMash())
                .season(recipe.getSeason())
                .build();
    }
}
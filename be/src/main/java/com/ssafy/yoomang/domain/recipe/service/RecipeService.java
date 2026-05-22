package com.ssafy.yoomang.domain.recipe.service;

import com.ssafy.yoomang.domain.recipe.dto.request.RecipeSearchCondition;
import com.ssafy.yoomang.domain.recipe.dto.response.LiteratureResponseDto;
import com.ssafy.yoomang.domain.recipe.dto.response.RecipeDetailResponseDto;
import com.ssafy.yoomang.domain.recipe.dto.response.RecipePageResponseDto;
import com.ssafy.yoomang.domain.recipe.dto.response.RecipeResponseDto;
import com.ssafy.yoomang.domain.recipe.entity.MongoRecipe;
import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import com.ssafy.yoomang.domain.recipe.repository.MongoRecipeRepository;
import com.ssafy.yoomang.domain.recipe.repository.RecipeRepository;
import com.ssafy.yoomang.domain.recipe.repository.RecipeSpecification;
import com.ssafy.yoomang.global.exception.CustomException;
import com.ssafy.yoomang.global.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class RecipeService {

    private final RecipeRepository recipeRepository;
    // 1. 위에서 만든 레포지토리 주입받기
    private final MongoRecipeRepository mongoRecipeRepository;

    // 1. 기존 유지: 전체 레시피 목록 조회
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

    // RecipeService.java
    public RecipePageResponseDto searchRecipes(RecipeSearchCondition condition, Pageable pageable) {
        Page<Recipe> recipePage = recipeRepository.findAll(RecipeSpecification.searchWith(condition), pageable);

        List<RecipeResponseDto> data = recipePage.getContent().stream()
                .map(recipe -> {
                    // Null 안전하게 문헌 이름 리스트 추출 (sources가 아예 없을 경우 빈 리스트 반환)
                    List<LiteratureResponseDto> literatures = recipe.getSources() != null ?
                            recipe.getSources().stream()
                                    .map(source -> LiteratureResponseDto.from(source.getLiterature())) // DTO 객체로 변환
                                    .collect(Collectors.toList())
                            : new ArrayList<>();

                    return RecipeResponseDto.builder()
                            .recipeId(recipe.getId())
                            .mappingKey(recipe.getMappingKey())
                            .title(recipe.getTitle())
                            .categoryType(recipe.getCategoryType())
                            .categoryGrain(recipe.getCategoryGrain())
                            .categoryMash(recipe.getCategoryMash())
                            .season(recipe.getSeason())
                            .literatureTitles(literatures) // 추출한 리스트 담기
                            .build();
                })
                .collect(Collectors.toList());

        RecipePageResponseDto.PageMeta meta = new RecipePageResponseDto.PageMeta(
                recipePage.getTotalElements(),
                recipePage.getTotalPages(),
                recipePage.getNumber(),
                recipePage.getSize()
        );

        return new RecipePageResponseDto(data, meta);
    }

    // RecipeService.java

    // RecipeService.java

    public RecipeDetailResponseDto getRecipeDetail(Long recipeId) {
        // 1. RDB(MySQL)에서 레시피 기본 정보 및 연관 엔티티 조회
        Recipe recipe = recipeRepository.findById(recipeId)
                .orElseThrow(() -> new CustomException(ErrorCode.RECIPE_NOT_FOUND));

        // 2. 몽고DB에서 mappingKey로 번역문 및 속도 정보 조회
        // MySQL에서 가져온 recipe의 mappingKey를 그대로 사용합니다.
        MongoRecipe mongoRecipe = mongoRecipeRepository.findByMappingKey(recipe.getMappingKey())
                .orElse(null);

        List<RecipeDetailResponseDto.LiteratureInfo> literatures = recipe.getSources().stream()
                .map(source -> {
                    var literature = source.getLiterature();
                    return RecipeDetailResponseDto.LiteratureInfo.builder()
                            .id(literature.getId())
                            .title(literature.getTitle())
                            .author(literature.getAuthor())
                            .writeAt(literature.getWriteAt())
                            .memo(literature.getMemo())
                            .build();
                })
                .collect(Collectors.toList());

        // 4. 재료 리스트 조립
        List<RecipeDetailResponseDto.IngredientInfo> ingredients = recipe.getRecipeIngredients().stream()
                .map(ri -> RecipeDetailResponseDto.IngredientInfo.builder()
                        .name(ri.getIngredient().getName())
                        .amount(ri.getAmount())
                        .unit(ri.getUnit())
                        .note(ri.getNote())
                        .build())
                .collect(Collectors.toList());

        // 5. 최종 DTO 조립 (RDB 데이터 + 몽고DB 데이터)
        return RecipeDetailResponseDto.builder()
                .recipeId(recipe.getId())
                .mappingKey(recipe.getMappingKey())
                .title(recipe.getTitle())
                .categoryType(recipe.getCategoryType())
                .categoryGrain(recipe.getCategoryGrain())
                .categoryMash(recipe.getCategoryMash())
                .season(recipe.getSeason())
                .era(recipe.getEra())
                .country(recipe.getCountry())
                .region(recipe.getRegion())
                .literatures(literatures)
                .ingredients(ingredients)
                // 몽고DB 데이터 매핑
                // 만약 몽고DB에 해당 mappingKey를 가진 데이터가 없으면 기본 문구가 나갑니다.
                .trsText(mongoRecipe != null ? mongoRecipe.getTrsText() : "해당 문헌의 상세 번역 내용이 준비 중입니다.")
                .speed(mongoRecipe != null ? mongoRecipe.getSpeed() : "정보 없음")
                .build();
    }
}
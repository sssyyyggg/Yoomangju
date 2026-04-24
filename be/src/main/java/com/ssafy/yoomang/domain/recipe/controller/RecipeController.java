package com.ssafy.yoomang.domain.recipe.controller;

import com.ssafy.yoomang.domain.recipe.dto.RecipeResponseDto;
import com.ssafy.yoomang.domain.recipe.service.RecipeService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/recipes")
@RequiredArgsConstructor
@Tag(name = "레시피 API", description = "전통주 레시피 조회 관련 API") // Swagger 문서용
public class RecipeController {

    private final RecipeService recipeService;

    @GetMapping("/search")
    @Operation(summary = "전체 레시피 목록 조회", description = "시뮬레이션 가능한 모든 레시피 목록을 반환합니다.")
    public ApiResponse<List<RecipeResponseDto>> getAllRecipes() {
        List<RecipeResponseDto> response = recipeService.getAllRecipes();
        return ApiResponse.success(response); // 우리가 만든 공통 응답 상자에 담기!
    }

    @GetMapping("/{recipeId}")
    @Operation(summary = "레시피 상세 조회", description = "특정 레시피의 상세 정보와 제조 과정을 반환합니다.")
    public ApiResponse<RecipeResponseDto> getRecipeDetail(@PathVariable Long recipeId) {
        RecipeResponseDto response = recipeService.getRecipeDetail(recipeId);
        return ApiResponse.success(response);
    }
}
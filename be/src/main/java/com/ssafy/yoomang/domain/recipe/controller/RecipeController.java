package com.ssafy.yoomang.domain.recipe.controller;

import com.ssafy.yoomang.domain.recipe.dto.request.RecipeSearchCondition;
import com.ssafy.yoomang.domain.recipe.dto.response.RecipePageResponseDto;
import com.ssafy.yoomang.domain.recipe.dto.response.RecipeResponseDto;
import com.ssafy.yoomang.domain.recipe.service.RecipeService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Pageable;
import org.springframework.data.web.PageableDefault;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/recipes")
@RequiredArgsConstructor
@Tag(name = "레시피 API", description = "전통주 레시피 조회 관련 API")
public class RecipeController {

    private final RecipeService recipeService;

    // 🌟 변경: 엔드포인트를 분리했습니다 (GET /api/recipes)
    @GetMapping
    @Operation(summary = "전체 레시피 목록 조회", description = "시뮬레이션 가능한 모든 레시피 목록을 반환합니다.")
    public ApiResponse<List<RecipeResponseDto>> getAllRecipes() {
        List<RecipeResponseDto> response = recipeService.getAllRecipes();
        return ApiResponse.success(response);
    }

    // 🌟 신규: 다중 필터 검색 API 추가 (GET /api/recipes/search)
    @GetMapping("/search")
    @Operation(summary = "레시피 다중 필터 검색", description = "검색어 및 카테고리 필터를 적용하여 레시피를 페이징 조회합니다. 계절 다중선택 데이터 예시 ex) ['봄', '가을']")
    public ApiResponse<RecipePageResponseDto> searchRecipes(
            @Valid @ModelAttribute RecipeSearchCondition condition,
            @PageableDefault(page = 0, size = 10) Pageable pageable) {

        RecipePageResponseDto response = recipeService.searchRecipes(condition, pageable);
        return ApiResponse.success(response);
    }

    // 🌟 유지: 상세 조회
    @GetMapping("/{recipeId}")
    @Operation(summary = "레시피 상세 조회", description = "특정 레시피의 상세 정보와 제조 과정을 반환합니다.")
    public ApiResponse<RecipeResponseDto> getRecipeDetail(@PathVariable Long recipeId) {
        RecipeResponseDto response = recipeService.getRecipeDetail(recipeId);
        return ApiResponse.success(response);
    }
}
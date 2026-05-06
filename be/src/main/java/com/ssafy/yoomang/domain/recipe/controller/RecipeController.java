package com.ssafy.yoomang.domain.recipe.controller;

import com.ssafy.yoomang.domain.recipe.dto.request.RecipeSearchCondition;
import com.ssafy.yoomang.domain.recipe.dto.response.*;
import com.ssafy.yoomang.domain.recipe.service.ClusterService;
import com.ssafy.yoomang.domain.recipe.service.LiteratureService;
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
    private final LiteratureService literatureService;
    private final ClusterService clusterService;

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

    // 상세 조회 API (에러 해결 지점: 반환 타입을 RecipeDetailResponseDto로 변경)
    @GetMapping("/{recipeId}")
    @Operation(summary = "레시피 상세 조회", description = "특정 레시피의 상세 정보와 제조 과정을 반환합니다.")
    public ApiResponse<RecipeDetailResponseDto> getRecipeDetail(@PathVariable Long recipeId) {
        // 서비스에서 RecipeDetailResponseDto를 반환하도록 이미 수정했으므로 변수 타입도 일치시켜줍니다.
        RecipeDetailResponseDto response = recipeService.getRecipeDetail(recipeId);
        return ApiResponse.success(response);
    }

    // 1. 문헌 목록 조회 (경로와 응답 규격 수정)
    @GetMapping("/literatures") // 실제 경로: GET /api/recipes/literatures
    @Operation(summary = "문헌 목록 조회", description = "필터링에 사용할 전체 문헌의 ID와 제목 리스트를 반환합니다.")
    public ApiResponse<List<LiteratureResponseDto>> getLiteratureList() {
        // 서비스에서 이미 DTO로 변환된 리스트를 가져옵니다.
        List<LiteratureResponseDto> response = literatureService.getAllLiteratureNav();
        return ApiResponse.success(response);
    }

    // 엔드포인트: GET /api/cluster/{recipe_id} (앞에 /api/recipe 등 기본 prefix가 있다면 맞춰주세요)
    // 🌟 반환 타입을 ApiResponse로 변경
    @GetMapping("/cluster/{recipe_id}")
    @Operation(summary = "레시피 군집 조회", description = "특정 레시피의 군집을 반환합니다.")
    public ApiResponse<ClusterResponseDto> getCluster(@PathVariable("recipe_id") String recipeId) {
        ClusterResponseDto response = clusterService.getRecipeCluster(recipeId);
        // 🌟 ApiResponse.success 로 감싸서 반환
        return ApiResponse.success(response);
    }
}
package com.ssafy.yoomang.domain.recipe.service;

import com.ssafy.yoomang.domain.recipe.dto.response.ClusterResponseDto;
import com.ssafy.yoomang.domain.recipe.entity.MongoRecipe; // 🌟 반드시 MongoRecipe를 임포트
import com.ssafy.yoomang.domain.recipe.repository.MongoRecipeRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class ClusterService {

    private final MongoRecipeRepository mongoRecipeRepository;

    public ClusterResponseDto getRecipeCluster(String recipeId) {
        // 🌟 에러 지점 수정: 좌변의 타입을 MongoRecipe로 변경하세요.
        MongoRecipe mongoRecipe = mongoRecipeRepository.findSimilarRecipesByRecipeId(recipeId)
                .orElseThrow(() -> new IllegalArgumentException("레시피 군집 데이터를 찾을 수 없습니다. ID: " + recipeId));

        // 이후 로직은 동일합니다.
        if (mongoRecipe.getSimilarRecipes() == null || mongoRecipe.getSimilarRecipes().isEmpty()) {
            return ClusterResponseDto.builder().result(List.of()).build();
        }

        List<ClusterResponseDto.SimilarRecipeDto> mappedResult = mongoRecipe.getSimilarRecipes().stream()
                .map(similar -> ClusterResponseDto.SimilarRecipeDto.builder()
                        .recipe_id(similar.getTargetId())
                        .title(similar.getTargetTitle())
                        .score(similar.getScore())
                        .matched_items(similar.getMatchedItems())
                        .missing_items(similar.getMissingItems())
                        .build())
                .collect(Collectors.toList());

        return ClusterResponseDto.builder()
                .result(mappedResult)
                .build();
    }
}
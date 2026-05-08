package com.ssafy.yoomang.domain.recipe.repository;

import com.ssafy.yoomang.domain.recipe.entity.MongoRecipe;
import org.springframework.data.mongodb.repository.MongoRepository;
import org.springframework.data.mongodb.repository.Query;

import java.util.List;
import java.util.Optional;

public interface MongoRecipeRepository extends MongoRepository<MongoRecipe, String> {
    // 엔티티 필드명인 mappingKey로 찾기
    Optional<MongoRecipe> findByMappingKey(String mappingKey);

    // _id 제외, similar_recipes 필드만 프로젝션(Projection)하여 조회
    @Query(value = "{ 'recipe_id' : ?0 }", fields = "{ 'similar_recipes' : 1, '_id' : 0 }")
    Optional<MongoRecipe> findSimilarRecipesByRecipeId(String recipeId);

    // 추가: 시뮬레이션 정상 데이터만 가져오기
    List<MongoRecipe> findByIsSimulatableTrue();
}
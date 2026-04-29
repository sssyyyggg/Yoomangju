package com.ssafy.yoomang.domain.recipe.repository;

import com.ssafy.yoomang.domain.recipe.entity.MongoRecipe;
import org.springframework.data.mongodb.repository.MongoRepository;

import java.util.Optional;

public interface MongoRecipeRepository extends MongoRepository<MongoRecipe, String> {
    // 엔티티 필드명인 mappingKey로 찾기
    Optional<MongoRecipe> findByMappingKey(String mappingKey);
}
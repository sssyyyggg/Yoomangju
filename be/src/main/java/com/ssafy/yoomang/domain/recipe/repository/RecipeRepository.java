package com.ssafy.yoomang.domain.recipe.repository;

import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;

// domain/recipe/repository/RecipeRepository.java
public interface RecipeRepository extends JpaRepository<Recipe, Long>, JpaSpecificationExecutor<Recipe> {
    // 텅 비어있어도 findById, findAll 같은 기본 DB 조회 기능 제공
    // JpaSpecificationExecutor를 상속받으면 findAll(Specification, Pageable) 사용
}
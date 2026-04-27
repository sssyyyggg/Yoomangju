package com.ssafy.yoomang.domain.recipe.repository;

import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import com.ssafy.yoomang.domain.recipe.entity.RecipeIngredient;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import java.util.List;

public interface RecipeIngredientRepository extends JpaRepository<RecipeIngredient, Long> {

    // 일반 조회 (N+1 발생 가능성 있음)
    // List<RecipeIngredient> findByRecipe(Recipe recipe);

    // 성능 최적화 조회: RecipeIngredient를 가져올 때 Ingredient도 한 방 쿼리로 싹 다 가져옴!
    @Query("SELECT ri FROM RecipeIngredient ri JOIN FETCH ri.ingredient WHERE ri.recipe = :recipe")
    List<RecipeIngredient> findByRecipeWithIngredient(@Param("recipe") Recipe recipe);
}
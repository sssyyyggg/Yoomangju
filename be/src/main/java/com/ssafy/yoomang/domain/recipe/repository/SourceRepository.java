package com.ssafy.yoomang.domain.recipe.repository;

import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import com.ssafy.yoomang.domain.recipe.entity.Source;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Optional;

public interface SourceRepository extends JpaRepository<Source, Long> {

    // ✅ Source를 기준으로 조회하므로 s.literature (O), s.recipe (O) 모두 접근 가능!
    @Query("SELECT s FROM Source s JOIN FETCH s.literature WHERE s.recipe = :recipe")
    Optional<Source> findByRecipeWithLiterature(@Param("recipe") Recipe recipe);
}
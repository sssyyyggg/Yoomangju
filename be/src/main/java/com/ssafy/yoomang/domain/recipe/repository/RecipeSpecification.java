package com.ssafy.yoomang.domain.recipe.repository;

import com.ssafy.yoomang.domain.recipe.dto.request.RecipeSearchCondition;
import com.ssafy.yoomang.domain.recipe.entity.Ingredient;
import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import com.ssafy.yoomang.domain.recipe.entity.RecipeIngredient;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.util.StringUtils;

import jakarta.persistence.criteria.Join;
import jakarta.persistence.criteria.Predicate;
import jakarta.persistence.criteria.Root;
import jakarta.persistence.criteria.Subquery;
import java.util.ArrayList;
import java.util.List;

public class RecipeSpecification {

    public static Specification<Recipe> searchWith(RecipeSearchCondition condition) {
        return (root, query, builder) -> {
            List<Predicate> predicates = new ArrayList<>();

            // 1. 필수 검색어 (서브쿼리 활용하여 엔티티 수정 없이 해결!)
            if (StringUtils.hasText(condition.getKeyword())) {
                String keywordLike = "%" + condition.getKeyword() + "%";

                // 서브쿼리: "키워드가 포함된 재료를 가진 레시피의 ID를 찾아라"
                Subquery<Long> subquery = query.subquery(Long.class);
                Root<RecipeIngredient> riRoot = subquery.from(RecipeIngredient.class);
                // RecipeIngredient -> Ingredient 조인
                Join<RecipeIngredient, Ingredient> ingredientJoin = riRoot.join("ingredient");

                subquery.select(riRoot.get("recipe").get("id")) // 서브쿼리 결과로 레시피 ID 반환
                        .where(builder.like(ingredientJoin.get("name"), keywordLike)); // 재료 이름 검색

                // 메인 조건: 레시피 제목에 포함되거나 OR 서브쿼리에서 찾은 ID에 해당하거나
                predicates.add(builder.or(
                        builder.like(root.get("title"), keywordLike),
                        builder.in(root.get("id")).value(subquery)
                ));
            }

            // 2. 선택적 카테고리 필터 (엔티티 필드명과 완벽 일치)
            if (StringUtils.hasText(condition.getCategoryType())) {
                predicates.add(builder.equal(root.get("categoryType"), condition.getCategoryType()));
            }
            if (StringUtils.hasText(condition.getCategoryGrain())) {
                predicates.add(builder.equal(root.get("categoryGrain"), condition.getCategoryGrain()));
            }
            if (StringUtils.hasText(condition.getCategoryMash())) {
                predicates.add(builder.equal(root.get("categoryMash"), condition.getCategoryMash()));
            }
            if (StringUtils.hasText(condition.getEra())) {
                predicates.add(builder.equal(root.get("era"), condition.getEra()));
            }
            if (StringUtils.hasText(condition.getCountry())) {
                predicates.add(builder.equal(root.get("country"), condition.getCountry()));
            }
            if (StringUtils.hasText(condition.getRegion())) {
                predicates.add(builder.equal(root.get("region"), condition.getRegion()));
            }

            // 조건들을 전부 AND로 묶어서 반환
            return builder.and(predicates.toArray(new Predicate[0]));
        };
    }
}
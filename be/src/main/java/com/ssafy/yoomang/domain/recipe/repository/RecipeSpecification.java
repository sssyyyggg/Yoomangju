package com.ssafy.yoomang.domain.recipe.repository;

import com.ssafy.yoomang.domain.recipe.dto.request.RecipeSearchCondition;
import com.ssafy.yoomang.domain.recipe.entity.*;
import jakarta.persistence.criteria.Join;
import jakarta.persistence.criteria.Predicate;
import jakarta.persistence.criteria.Root;
import jakarta.persistence.criteria.Subquery;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.util.StringUtils;

import java.util.ArrayList;
import java.util.List;

public class RecipeSpecification {

    public static Specification<Recipe> searchWith(RecipeSearchCondition condition) {
        return (root, query, builder) -> {
            List<Predicate> predicates = new ArrayList<>();

            // 1. 필수 검색어
            if (StringUtils.hasText(condition.getKeyword())) {
                String keywordLike = "%" + condition.getKeyword() + "%";

                Subquery<Long> subquery = query.subquery(Long.class);
                Root<RecipeIngredient> riRoot = subquery.from(RecipeIngredient.class);
                Join<RecipeIngredient, Ingredient> ingredientJoin = riRoot.join("ingredient");

                subquery.select(riRoot.get("recipe").get("id"))
                        .where(builder.like(ingredientJoin.get("name"), keywordLike));

                predicates.add(builder.or(
                        builder.like(root.get("title"), keywordLike),
                        builder.in(root.get("id")).value(subquery)
                ));
            }

            // 2. 선택적 카테고리 필터 (기존 동일)
            if (StringUtils.hasText(condition.getCategoryType())) {
                predicates.add(builder.equal(root.get("categoryType"), condition.getCategoryType()));
            }
            if (StringUtils.hasText(condition.getCategoryGrain())) {
                predicates.add(builder.equal(root.get("categoryGrain"), condition.getCategoryGrain()));
            }
            if (StringUtils.hasText(condition.getCategoryMash())) {
                predicates.add(builder.equal(root.get("categoryMash"), condition.getCategoryMash()));
            }
            // 문헌 ID 필터 (엔티티 연관관계 없이 서브쿼리로 처리)
            if (condition.getLiteratureId() != null) {
                // "Source 테이블에서 literatureId가 일치하는 레시피 ID들을 가져와라"라는 서브쿼리 생성
                Subquery<Long> litSubquery = query.subquery(Long.class);
                Root<Source> sRoot = litSubquery.from(Source.class);

                litSubquery.select(sRoot.get("recipe").get("id"))
                        .where(builder.equal(sRoot.get("literature").get("id"), condition.getLiteratureId()));

                // 메인 쿼리: "레시피 ID가 위 서브쿼리 결과에 포함되는가?"
                predicates.add(builder.in(root.get("id")).value(litSubquery));
            }

            // 다중 선택이 가능한 계절(Season) 필터 로직
            if (StringUtils.hasText(condition.getSeason())) {
                // 프론트에서 온 "봄,가을" 문자열을 쉼표 기준으로 쪼갭니다.
                String[] selectedSeasons = condition.getSeason().split(",");
                List<Predicate> seasonPredicates = new ArrayList<>();

                for (String season : selectedSeasons) {
                    // 공백 제거 후 LIKE 검색어 생성 (예: "%봄%")
                    String seasonLike = "%" + season.trim() + "%";
                    seasonPredicates.add(builder.like(root.get("season"), seasonLike));
                }

                // 쪼개진 계절 조건들을 OR 연산자로 묶어서 메인 조건에 추가합니다.
                // -> (season LIKE '%봄%' OR season LIKE '%가을%')
                predicates.add(builder.or(seasonPredicates.toArray(new Predicate[0])));
            }

            return builder.and(predicates.toArray(new Predicate[0]));
        };
    }
}
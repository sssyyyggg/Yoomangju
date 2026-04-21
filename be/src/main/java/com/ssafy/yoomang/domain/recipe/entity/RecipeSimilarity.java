package com.ssafy.yoomang.domain.recipe.entity;

import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "recipe_similarity")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor
@Builder
public class RecipeSimilarity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "source_id", nullable = false)
    private Recipe sourceRecipe; // 기준 레시피

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "target_id", nullable = false)
    private Recipe targetRecipe; // 추천 대상 레시피

    @Column(nullable = false, precision = 5, scale = 2)
    private Double score; // 자카드 유사도

    // JSON 타입은 별도의 AttributeConverter를 만들어 List<String>으로 매핑하거나 String으로 둡니다.
    @Column(name = "matched_items", columnDefinition = "json")
    private String matchedItems;

    @Column(name = "missing_items", columnDefinition = "json")
    private String missingItems;
}
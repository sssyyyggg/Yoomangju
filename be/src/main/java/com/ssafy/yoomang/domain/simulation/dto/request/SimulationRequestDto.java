package com.ssafy.yoomang.domain.simulation.dto.request;

import lombok.Getter;
import lombok.NoArgsConstructor;
import java.util.List;

@Getter
@NoArgsConstructor
public class SimulationRequestDto {
    private String recipeId;             // 기준이 되는 원본 레시피 ID
    private Integer temperature;         // 발효 온도
    private Integer fermentationDays;    // 발효 일수
    private List<IngredientDto> ingredients; // 유저가 조절한 재료 리스트

    @Getter
    @NoArgsConstructor
    public static class IngredientDto {
        private String name;
        private Double amount;
    }
}
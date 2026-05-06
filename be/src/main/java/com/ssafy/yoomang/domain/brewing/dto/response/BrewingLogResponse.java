package com.ssafy.yoomang.domain.brewing.dto.response;

import com.ssafy.yoomang.domain.brewing.entity.BrewingLog;
import com.ssafy.yoomang.domain.brewing.entity.BrewingStatus;
import lombok.Builder;
import lombok.Getter;
import java.time.LocalDate;

@Getter
@Builder
public class BrewingLogResponse {
    private Long logId;
    private Long recipeId;
    private String recipeTitle;
    private String literatureName; // 추가
    private String title;
    private LocalDate startDate;
    private LocalDate expectedEndDate;
    private BrewingStatus status;
    private String memo;
    private String mappingKey;

    public static BrewingLogResponse from(BrewingLog log) {
        return BrewingLogResponse.builder()
                .logId(log.getId())
                .recipeId(log.getRecipe() != null ? log.getRecipe().getId() : null)
                .recipeTitle(log.getRecipe() != null ? log.getRecipe().getTitle() : null)
                .mappingKey(log.getRecipe() != null ? log.getRecipe().getMappingKey() : null)
                .literatureName(log.getLiteratureName()) // 🌟 엔티티에서 꺼내기
                .title(log.getTitle())
                .startDate(log.getStartDate())
                .expectedEndDate(log.getExpectedEndDate())
                .status(log.getStatus())
                .memo(log.getMemo())
                .build();
    }
}
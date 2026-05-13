package com.ssafy.yoomang.domain.brewing.dto.response;

import com.ssafy.yoomang.domain.brewing.entity.BrewingLog;
import com.ssafy.yoomang.domain.brewing.entity.BrewingStatus;
import lombok.Builder;
import lombok.Getter;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;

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
//    private String memo;
    private List<BrewingMemoResponse> memos;
    private String mappingKey;

    public static BrewingLogResponse from(BrewingLog log) {

        // 메모 리스트 변환 로직 추가
        List<BrewingMemoResponse> memoResponses = log.getMemos() != null
                ? log.getMemos().stream().map(BrewingMemoResponse::from).toList()
                : new ArrayList<>();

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
                .memos(memoResponses) // 교체된 부분
                .build();
    }
}
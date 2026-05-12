package com.ssafy.yoomang.domain.brewing.dto.response;

import com.ssafy.yoomang.domain.brewing.entity.BrewingMemo;
import lombok.Builder;
import lombok.Getter;
import java.time.LocalDateTime;

@Getter
@Builder
public class BrewingMemoResponse {
    private Long memoId;
    private String title;
    private String content;
    private LocalDateTime createdAt;

    public static BrewingMemoResponse from(BrewingMemo memo) {
        return BrewingMemoResponse.builder()
                .memoId(memo.getId())
                .title(memo.getTitle())
                .content(memo.getContent())
                .createdAt(memo.getCreatedAt())
                .build();
    }
}
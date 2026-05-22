package com.ssafy.yoomang.domain.chat.dto.response;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import java.time.LocalDateTime;
import java.util.List;

@Getter
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ChatMessageResponseDto {

    // 방금 생성된(또는 유지되는) 세션 ID를 프론트엔드가 알 수 있게 응답에 포함
    private String sessionId;

    private String messageId;
    private String role;
    private String content;
    private LocalDateTime timestamp;
    // 기존: Mapping Key (예: "V3_SLGJ_007") 유지
    private List<String> relatedRecipeIds;

    private List<Long> recipeIds;

    private List<RecipeInfo> recipeInfos;

    @Getter
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class RecipeInfo {
        private Long recipeId;  // RDB PK (상세 페이지 이동용)
        private String title;   // 술 이름 (예: 두강주)
        private String source;  // 문헌명 (예: 홍씨주방문)
    }
}
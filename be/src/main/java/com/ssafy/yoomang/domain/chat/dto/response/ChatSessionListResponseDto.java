// 패키지: com.ssafy.yoomang.domain.chat.dto.response
package com.ssafy.yoomang.domain.chat.dto.response;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Getter
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ChatSessionListResponseDto {

    private String sessionId;
    private String title;
    private String lastMessagePreview;
    private LocalDateTime updatedAt;

}
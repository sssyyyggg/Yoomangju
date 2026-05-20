package com.ssafy.yoomang.domain.chat.dto.request;

import jakarta.validation.constraints.NotBlank;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Getter
@NoArgsConstructor
public class ChatbotAskRequestDto {

    // 프론트에서 첫 질문일 때는 null로 보내고, 두 번째 질문부터는 받은 ID를 넣어 보냅니다.
    private String sessionId;

    @NotBlank(message = "질문은 필수입니다.")
    private String question;

    private String liquorType;
}
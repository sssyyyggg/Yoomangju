package com.ssafy.yoomang.domain.chat.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotBlank;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

@Getter
@Setter
@NoArgsConstructor
public class ChatbotRequestDto {

    @NotBlank(message = "세션 ID는 필수입니다.")
    @JsonProperty("session_id") // JSON의 session_id를 자바의 sessionId로 자동 매핑
    private String sessionId;

    @NotBlank(message = "사용자의 질문(프롬프트)은 필수입니다.")
    @JsonProperty("user_prompt")
    private String userPrompt;
}
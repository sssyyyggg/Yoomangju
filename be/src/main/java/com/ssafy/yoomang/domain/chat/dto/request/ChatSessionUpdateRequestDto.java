package com.ssafy.yoomang.domain.chat.dto.request;

import jakarta.validation.constraints.NotBlank;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Getter
@NoArgsConstructor
public class ChatSessionUpdateRequestDto {
    @NotBlank(message = "변경할 제목을 입력해주세요.")
    private String title;
}
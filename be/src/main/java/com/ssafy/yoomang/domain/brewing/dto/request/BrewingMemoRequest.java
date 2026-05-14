package com.ssafy.yoomang.domain.brewing.dto.request;

import jakarta.validation.constraints.NotBlank;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Getter
@NoArgsConstructor
public class BrewingMemoRequest {
    @NotBlank(message = "메모 제목을 입력해주세요.")
    private String title;

    @NotBlank(message = "메모 내용을 입력해주세요.")
    private String content;
}
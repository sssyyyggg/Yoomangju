package com.ssafy.yoomang.domain.user.dto.response;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;

@Getter
@AllArgsConstructor
@Builder
public class LoginResponseDto {

    @Schema(description = "JWT 토큰")
    private String accessToken;

    private Long userId;
    private String nickname;
}

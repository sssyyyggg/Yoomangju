package com.ssafy.yoomang.domain.user.dto.response;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;

@Getter
@AllArgsConstructor
@Builder
public class SignupResponseDto {

    private Long userId;
    private String email;
    private String nickname;
}

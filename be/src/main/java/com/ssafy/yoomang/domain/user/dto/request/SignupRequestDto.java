package com.ssafy.yoomang.domain.user.dto.request;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Getter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class SignupRequestDto {

    @Schema(description = "이메일", example = "test@test.com")
    @NotBlank
    @Email
    private String email;

    @Schema(description = "비밀번호", example = "test1234")
    @NotBlank
    @Size(min = 8, max = 20)
    private String password;

    @Schema(description = "닉네임", example = "테스트")
    @NotBlank
    @Size(min = 2, max = 10)
    private String nickname;
}

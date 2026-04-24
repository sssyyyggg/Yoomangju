package com.ssafy.yoomang.domain.user.controller;

import com.ssafy.yoomang.domain.user.dto.LoginRequestDto;
import com.ssafy.yoomang.domain.user.dto.LoginResponseDto;
import com.ssafy.yoomang.domain.user.dto.SignupRequestDto;
import com.ssafy.yoomang.domain.user.dto.SignupResponseDto;
import com.ssafy.yoomang.domain.user.service.AuthService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequiredArgsConstructor
@RequestMapping("/api/auth")
public class AuthController {

    private final AuthService authService;

    @Operation(summary = "회원가입", description = "이메일, 비밀번호, 닉네임으로 회원가입")
    @PostMapping("/signup")
    public ApiResponse<SignupResponseDto> signup(
            @Valid @RequestBody SignupRequestDto requestDto
    ) {
        SignupResponseDto response = authService.signup(requestDto);
        return ApiResponse.success(response);
    }

    @Operation(summary = "로그인", description = "이메일과 비밀번호로 로그인")
    @PostMapping("/login")
    public ApiResponse<LoginResponseDto> login(
            @Valid @RequestBody LoginRequestDto requestDto
    ) {
        LoginResponseDto response = authService.login(requestDto);
        return ApiResponse.success(response);
    }
}
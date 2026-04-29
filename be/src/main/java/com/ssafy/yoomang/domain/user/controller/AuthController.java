package com.ssafy.yoomang.domain.user.controller;

import com.ssafy.yoomang.domain.user.dto.request.LoginRequestDto;
import com.ssafy.yoomang.domain.user.dto.response.LoginResponseDto;
import com.ssafy.yoomang.domain.user.dto.request.SignupRequestDto;
import com.ssafy.yoomang.domain.user.dto.response.SignupResponseDto;
import com.ssafy.yoomang.domain.user.service.AuthService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import jakarta.servlet.http.Cookie;
import jakarta.servlet.http.HttpServletResponse;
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

    @Operation(summary = "로그인", description = "이메일과 비밀번호로 로그인 및 쿠키 발급")
    @PostMapping("/login")
    public ApiResponse<LoginResponseDto> login(
            @Valid @RequestBody LoginRequestDto requestDto,
            HttpServletResponse response
    ) {
        // 1. 서비스 로직 수행 (토큰 포함된 응답 DTO 가져오기)
        LoginResponseDto loginResponse = authService.login(requestDto);

        // 2. 쿠키 생성 (AccessToken 담기)
        Cookie cookie = new Cookie("accessToken", loginResponse.getAccessToken());

        cookie.setHttpOnly(true);   // JS 접근 방지 (XSS 보안)
        cookie.setSecure(false);    // 개발 환경: false, 배포 환경(HTTPS): true
        cookie.setPath("/");        // 서비스 전체 경로에서 쿠키 유효
        cookie.setMaxAge(60 * 60);  // 유효 기간 1시간 (초 단위)

        // 3. 응답 헤더에 쿠키 추가
        response.addCookie(cookie);

        // (선택) 보안을 위해 클라이언트에게 보내는 JSON 바디에서는 토큰 제거 가능
        // loginResponse.setAccessToken(null);

        return ApiResponse.success(loginResponse);
    }

    @Operation(summary = "로그아웃", description = "발급된 쿠키 무효화")
    @PostMapping("/logout")
    public ApiResponse<Void> logout(HttpServletResponse response) {
        // 동일한 이름의 쿠키를 만들고 유효 시간을 0으로 설정하여 삭제
        Cookie cookie = new Cookie("accessToken", null);
        cookie.setHttpOnly(true);
        cookie.setPath("/");
        cookie.setMaxAge(0);

        response.addCookie(cookie);

        return ApiResponse.success(null);
    }
}
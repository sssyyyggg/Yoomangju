package com.ssafy.yoomang.domain.user.controller;

import com.ssafy.yoomang.domain.user.dto.request.LoginRequestDto;
import com.ssafy.yoomang.domain.user.dto.request.SignupRequestDto;
import com.ssafy.yoomang.domain.user.dto.response.LoginResponseDto;
import com.ssafy.yoomang.domain.user.dto.response.SignupResponseDto;
import com.ssafy.yoomang.domain.user.service.AuthService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import jakarta.servlet.http.Cookie;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequiredArgsConstructor
@RequestMapping("/api/auth")
public class AuthController {

    private final AuthService authService;

    @Operation(summary = "회원가입", description = "이메일, 비밀번호, 닉네임으로 회원가입")
    @PostMapping("/signup")
    public ApiResponse<SignupResponseDto> signup(@Valid @RequestBody SignupRequestDto requestDto) {
        SignupResponseDto response = authService.signup(requestDto);
        return ApiResponse.success(response);
    }

    @Operation(summary = "로그인", description = "이메일과 비밀번호로 로그인 및 쿠키 발급")
    @PostMapping("/login")
    public ApiResponse<LoginResponseDto> login(@Valid @RequestBody LoginRequestDto requestDto, HttpServletResponse response) {
        LoginResponseDto loginResponse = authService.login(requestDto);

        Cookie cookie = new Cookie("accessToken", loginResponse.getAccessToken());
        cookie.setHttpOnly(true);
        cookie.setSecure(false);
        cookie.setPath("/");
        cookie.setMaxAge(60 * 60);

        response.addCookie(cookie);
        return ApiResponse.success(loginResponse);
    }

    @Operation(summary = "로그아웃", description = "발급된 쿠키 무효화 및 토큰 블랙리스트 처리")
    @PostMapping("/logout")
    public ApiResponse<Void> logout(
            HttpServletRequest request,
            HttpServletResponse response,
            @AuthenticationPrincipal UserDetails userDetails,
            @RequestHeader(value = "X-User-Id", defaultValue = "1") Long testUserId
    ) {
        // 1. 쿠키에서 현재 Access Token 찾기
        String accessToken = null;
        Cookie[] cookies = request.getCookies();
        if (cookies != null) {
            for (Cookie c : cookies) {
                if ("accessToken".equals(c.getName())) {
                    accessToken = c.getValue();
                    break;
                }
            }
        }

        // 2. PK 가져오기 (실제 운영 시 주석 해제)
        Long userId = testUserId;
        // if (userDetails != null) userId = Long.parseLong(userDetails.getUsername());

        // 3. 토큰이 존재하면 블랙리스트 처리 로직 실행
        if (accessToken != null) {
            authService.logout(accessToken, userId);
        }

        // 4. 클라이언트 브라우저의 쿠키 강제 삭제
        Cookie cookie = new Cookie("accessToken", null);
        cookie.setHttpOnly(true);
        cookie.setPath("/");
        cookie.setMaxAge(0);
        response.addCookie(cookie);

        return ApiResponse.success(null);
    }

    /**
     * 🌟 1. 비밀번호 재설정 요청 (인증 코드 발송)
     * POST /auth/password/reset-request
     */
    @Operation(summary = "비밀번호 수정 코드 요청", description = "비밀번호 수정 시 인증에 필요한 코드를 해당 이메일로 전송")
    @PostMapping("/password/reset-request")
    public ResponseEntity<?> requestPasswordReset(@RequestBody Map<String, String> request) {
        String email = request.get("email");

        // 이메일 파라미터가 비어있는지 간단한 검증
        if (email == null || email.trim().isEmpty()) {
            return ResponseEntity.badRequest().body(Map.of("message", "이메일을 입력해주세요."));
        }

        authService.sendPasswordResetCode(email);

        // 💡 명세서에 맞춘 응답
        return ResponseEntity.ok(Map.of("message", "비밀번호 코드 발송"));
    }

    /**
     * 🌟 2. 비밀번호 재설정 완료 (검증 및 DB 업데이트)
     * POST /auth/password/reset
     */
    @Operation(summary = "비밀번호 수정", description = "발급받은 코드 인증 요청 및 비밀번호 수정 요청")
    @PostMapping("/password/reset")
    public ResponseEntity<?> resetPassword(@RequestBody Map<String, String> request) {
        String email = request.get("email");
        String authCode = request.get("auth_code");
        String newPassword = request.get("new_password");

        // 필수 파라미터 검증
        if (email == null || authCode == null || newPassword == null) {
            return ResponseEntity.badRequest().body(Map.of("message", "필수 정보가 누락되었습니다."));
        }

        authService.resetPassword(email, authCode, newPassword);

        // 💡 명세서에 맞춘 응답
        return ResponseEntity.ok(Map.of("message", "비밀번호 변경 완료"));
    }
}
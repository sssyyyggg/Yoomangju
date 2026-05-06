package com.ssafy.yoomang.domain.user.controller;

import com.ssafy.yoomang.domain.user.dto.request.LoginRequestDto;
import com.ssafy.yoomang.domain.user.dto.request.SignupRequestDto;
import com.ssafy.yoomang.domain.user.dto.response.LoginResponseDto;
import com.ssafy.yoomang.domain.user.dto.response.SignupResponseDto;
import com.ssafy.yoomang.domain.user.service.AuthService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.ExampleObject;
import io.swagger.v3.oas.annotations.parameters.RequestBody;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.servlet.http.Cookie;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@Tag(name = "인증(Auth) API", description = "회원가입, 로그인, 비밀번호 재설정 등 인증 관련 API")
@RestController
@RequiredArgsConstructor
@RequestMapping("/api/auth")
public class AuthController {

    private final AuthService authService;

    @Operation(summary = "회원가입", description = "이메일, 비밀번호, 닉네임으로 회원가입")
    @PostMapping("/signup")
    public ApiResponse<SignupResponseDto> signup(@Valid @org.springframework.web.bind.annotation.RequestBody SignupRequestDto requestDto) {
        SignupResponseDto response = authService.signup(requestDto);
        return ApiResponse.success(response);
    }

    @Operation(summary = "로그인", description = "이메일과 비밀번호로 로그인 및 쿠키 발급")
    @PostMapping("/login")
    public ApiResponse<LoginResponseDto> login(@Valid @org.springframework.web.bind.annotation.RequestBody LoginRequestDto requestDto, HttpServletResponse response) {
        LoginResponseDto loginResponse = authService.login(requestDto);

        Cookie cookie = new Cookie("accessToken", loginResponse.getAccessToken());
        cookie.setHttpOnly(true);
        cookie.setSecure(true);
        cookie.setPath("/");
        cookie.setMaxAge(60 * 60);
        cookie.setAttribute("SameSite", "None");

        response.addCookie(cookie);
        return ApiResponse.success(loginResponse);
    }

    @Operation(summary = "로그아웃", description = "발급된 쿠키 무효화 및 토큰 블랙리스트 처리")
    @PostMapping("/logout")
    public ApiResponse<Void> logout(
            HttpServletRequest request,
            HttpServletResponse response,
            // 🌟 1. UserDetails 대신 바로 Long 타입으로 받습니다!
            @AuthenticationPrincipal Long userId
    ) {
        // 🌟 2. 방어 로직: 토큰이 없거나 잘못되어 userId가 null로 들어오면 막아줍니다.
        if (userId == null) {
            return ApiResponse.error(401, "인증되지 않은 사용자입니다. (로그인이 필요합니다)");
        }

        // 🌟 3. userDetails.getUsername() 파싱 로직 삭제! (이미 userId를 받았으니까요)

        // 4. 쿠키에서 현재 Access Token 찾기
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

        // 스웨거 테스트를 위해 헤더에서도 한 번 더 찾아줍니다.
        if (accessToken == null) {
            String bearerToken = request.getHeader("Authorization");
            if (bearerToken != null && bearerToken.startsWith("Bearer ")) {
                accessToken = bearerToken.substring(7);
            }
        }

        // 5. 토큰 블랙리스트 처리
        if (accessToken != null) {
            authService.logout(accessToken, userId);
        }

        // 6. 쿠키 삭제
        Cookie cookie = new Cookie("accessToken", null);
        cookie.setHttpOnly(true);
        cookie.setPath("/");
        cookie.setMaxAge(0);
        response.addCookie(cookie);

        return ApiResponse.success("로그아웃 되었습니다.");
    }

    @Operation(summary = "비밀번호 수정 코드 요청",
            description = "비밀번호 수정 시 인증에 필요한 코드를 해당 이메일로 전송")
    @PostMapping("/password/reset-request")
    public ApiResponse<Void> requestPasswordReset( // 🌟 타입 변경
                                                   @RequestBody(
                                                           content = @Content(
                                                                   examples = @ExampleObject(value = "{\"email\":\"test@test.com\"}")
                                                           )
                                                   )
                                                   @org.springframework.web.bind.annotation.RequestBody Map<String, String> request) {
        String email = request.get("email");

        if (email == null || email.trim().isEmpty()) {
            // 🌟 400 Bad Request 에러 응답 처리
            return ApiResponse.error(400, "이메일을 입력해주세요.");
        }

        authService.sendPasswordResetCode(email);
        // 🌟 성공 메시지 응답
        return ApiResponse.success("비밀번호 코드 발송");
    }

    @Operation(summary = "비밀번호 수정",
            description = "발급받은 코드 인증 요청 및 비밀번호 수정 요청")
    @PostMapping("/password/reset")
    public ApiResponse<Void> resetPassword( // 🌟 타입 변경
                                            @RequestBody(
                                                    content = @Content(
                                                            examples = @ExampleObject(value = "{\"email\":\"test@test.com\", \"auth_code\":\"123456\", \"new_password\":\"newPassword123!\"}")
                                                    )
                                            )
                                            @org.springframework.web.bind.annotation.RequestBody Map<String, String> request) {
        String email = request.get("email");
        String authCode = request.get("auth_code");
        String newPassword = request.get("new_password");

        if (email == null || authCode == null || newPassword == null) {
            // 🌟 400 Bad Request 에러 응답 처리
            return ApiResponse.error(400, "필수 정보가 누락되었습니다.");
        }

        authService.resetPassword(email, authCode, newPassword);
        // 🌟 성공 메시지 응답
        return ApiResponse.success("비밀번호 변경 완료");
    }
}
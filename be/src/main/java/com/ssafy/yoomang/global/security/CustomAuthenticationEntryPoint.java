package com.ssafy.yoomang.global.security;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.yoomang.global.exception.ErrorCode;
import com.ssafy.yoomang.global.util.ApiResponse;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.web.AuthenticationEntryPoint;
import org.springframework.stereotype.Component;

import java.io.IOException;

@Component
@RequiredArgsConstructor
public class CustomAuthenticationEntryPoint implements AuthenticationEntryPoint {

    private final ObjectMapper objectMapper;

    @Override
    public void commence(HttpServletRequest request, HttpServletResponse response,
                         AuthenticationException authException) throws IOException {

        response.setContentType("application/json;charset=UTF-8");
        response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);

        // 영관님의 ApiResponse 포맷 적용
        ApiResponse<Void> apiResponse = ApiResponse.error(
                ErrorCode.UNAUTHORIZED.getStatus(),
                "로그인이 필요한 서비스입니다."
        );

        response.getWriter().write(objectMapper.writeValueAsString(apiResponse));
    }
}
package com.ssafy.yoomang.global.security.jwt;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.Cookie;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.authentication.WebAuthenticationDetailsSource;
import org.springframework.util.ObjectUtils;
import org.springframework.util.StringUtils;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.Collections;

@Slf4j
@RequiredArgsConstructor
public class JwtAuthenticationFilter extends OncePerRequestFilter {

    private final JwtProvider jwtProvider;
    // 🌟 추가: 블랙리스트 확인용 Redis
    private final RedisTemplate<String, String> redisTemplate;

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain filterChain)
            throws ServletException, IOException {

        // 1. 쿠키에서 JWT 토큰 추출
        String token = resolveToken(request);

        try {
            // 2. 토큰 유효성 검사
            if (StringUtils.hasText(token) && jwtProvider.validateToken(token)) {

                // 🌟 3. Redis에서 해당 토큰이 블랙리스트에 있는지 확인
                String isLogout = redisTemplate.opsForValue().get(token);

                // 블랙리스트에 없다면 (정상 요청)
                if (ObjectUtils.isEmpty(isLogout)) {
                    Long userId = jwtProvider.getUserId(token);

                    UsernamePasswordAuthenticationToken authentication = new UsernamePasswordAuthenticationToken(
                            userId, null, Collections.emptyList()
                    );

                    authentication.setDetails(new WebAuthenticationDetailsSource().buildDetails(request));
                    SecurityContextHolder.getContext().setAuthentication(authentication);
                } else {
                    // 블랙리스트에 있다면 인증 객체를 만들지 않고 넘어감 (401 에러 유도)
                    log.warn("🚨 블랙리스트에 등록된 만료(로그아웃) 토큰으로 접근 시도!");
                }
            }
        } catch (Exception e) {
            log.warn("JWT 처리 중 예외 발생: {}", e.getMessage());
        }

        filterChain.doFilter(request, response);
    }

    // 🌟 수정된 토큰 추출 로직 (헤더와 쿠키 모두 검사)
    private String resolveToken(HttpServletRequest request) {
        // 1. 헤더에서 추출 시도 (스웨거, 포스트맨, 앱 클라이언트용)
        String bearerToken = request.getHeader("Authorization");
        if (StringUtils.hasText(bearerToken) && bearerToken.startsWith("Bearer ")) {
            return bearerToken.substring(7); // "Bearer " 이후의 찐 토큰만 잘라서 반환
        }

        // 2. 헤더에 없다면 쿠키에서 추출 시도 (웹 프론트엔드용)
        Cookie[] cookies = request.getCookies();
        if (cookies != null) {
            for (Cookie cookie : cookies) {
                if ("accessToken".equals(cookie.getName())) {
                    return cookie.getValue();
                }
            }
        }

        // 둘 다 없으면 토큰이 없는 것
        return null;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        String path = request.getRequestURI();

        return path.startsWith("/swagger-ui")
                || path.startsWith("/v3/api-docs")
                || path.startsWith("/swagger-resources")
                || path.startsWith("/webjars")
                || path.contains("swagger")
                || path.contains("api-docs")
                || path.startsWith("/api/auth/signup")
                || path.startsWith("/api/auth/login");
    }
}
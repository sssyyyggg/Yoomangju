package com.ssafy.yoomang.global.config;

import com.ssafy.yoomang.global.security.jwt.JwtAuthenticationFilter;
import com.ssafy.yoomang.global.security.jwt.JwtProvider;
import lombok.RequiredArgsConstructor;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;

@Configuration
@EnableWebSecurity
@RequiredArgsConstructor
public class SecurityConfig {

    // 1. 필터(Filter) 대신 프로바이더(Provider)만 주입받습니다. (순환 참조 원천 봉쇄)
    private final JwtProvider jwtProvider;

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {

        http
                .csrf(csrf -> csrf.disable())
                .formLogin(form -> form.disable())
                .httpBasic(basic -> basic.disable())

                // 2. JWT 사용 시 세션은 반드시 STATELESS!
                .sessionManagement(session -> session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))

                .authorizeHttpRequests(auth -> auth
                        .requestMatchers(
                                "/api/auth/signup",
                                "/api/auth/login",
                                "/swagger-ui/**",
                                "/v3/api-docs/**",
                                "/api/v1/test/**" // 아까 만든 테스트용 API가 있다면 허용
                        ).permitAll()
                        .requestMatchers("/api/recipes/chatbot").permitAll() // 🌟 이 경로를 인증 없이 허용
                        .anyRequest().authenticated()
                )
                // 3. 필터를 여기서 직접 생성해서 넣어줍니다.
                // 이렇게 하면 순환 참조가 발생하지 않습니다.
                .addFilterBefore(new JwtAuthenticationFilter(jwtProvider), UsernamePasswordAuthenticationFilter.class);

        return http.build();
    }

    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    // ⚠️ 하단에 있던 @Bean JwtAuthenticationFilter 메서드는 완전히 삭제하세요!
}
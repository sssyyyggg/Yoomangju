package com.ssafy.yoomang.domain.user.service;

import com.ssafy.yoomang.domain.user.dto.request.LoginRequestDto;
import com.ssafy.yoomang.domain.user.dto.request.SignupRequestDto;
import com.ssafy.yoomang.domain.user.dto.response.LoginResponseDto;
import com.ssafy.yoomang.domain.user.dto.response.SignupResponseDto;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.entity.UserLevel;
import com.ssafy.yoomang.domain.user.repository.UserLevelRepository;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
import com.ssafy.yoomang.global.exception.CustomException;
import com.ssafy.yoomang.global.exception.ErrorCode;
import com.ssafy.yoomang.global.security.jwt.JwtProvider;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.concurrent.TimeUnit;

@Slf4j
@Service
@RequiredArgsConstructor
@Transactional
public class AuthService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final UserLevelRepository userLevelRepository;
    private final JwtProvider jwtProvider;

    // Redis 사용을 위한 템플릿
    private final RedisTemplate<String, String> redisTemplate;

    public SignupResponseDto signup(SignupRequestDto requestDto) {

        // 1. 이메일 전처리
        String email = requestDto.getEmail().trim().toLowerCase();

        // 2. 중복 체크
        if (userRepository.existsByEmail(email)) {
            throw new CustomException(ErrorCode.DUPLICATE_EMAIL);
        }

        // 3. 비밀번호 암호화
        String encodedPassword = passwordEncoder.encode(requestDto.getPassword());

        // 4. 기본 레벨 조회
        UserLevel defaultLevel = userLevelRepository
                .findByLevelName("초보 양조자")
                .orElseThrow(() -> new CustomException(ErrorCode.INTERNAL_SERVER_ERROR));

        // 5. 엔티티 생성
        User user = User.builder()
                .email(email)
                .password(encodedPassword)
                .nickname(requestDto.getNickname())
                .userLevel(defaultLevel)
                .currentExp(0)
                .build();

        // 6. 저장
        User savedUser = userRepository.save(user);

        // 7. 응답 DTO 변환
        return SignupResponseDto.builder()
                .userId(savedUser.getId())
                .email(savedUser.getEmail())
                .nickname(savedUser.getNickname())
                .build();
    }

    public LoginResponseDto login(LoginRequestDto requestDto) {

        // 1. 이메일 전처리
        String email = requestDto.getEmail().trim().toLowerCase();

        // 2. 사용자 조회
        User user = userRepository.findByEmail(email)
                .orElseThrow(() -> new CustomException(ErrorCode.USER_NOT_FOUND));

        // 3. 비밀번호 검증
        if (!passwordEncoder.matches(requestDto.getPassword(), user.getPassword())) {
            throw new CustomException(ErrorCode.INVALID_PASSWORD);
        }

        // 4. JWT 생성
        String accessToken = jwtProvider.createToken(user.getId());

        // 5. 응답
        return LoginResponseDto.builder()
                .accessToken(accessToken)
                .userId(user.getId())
                .nickname(user.getNickname())
                .build();
    }

    // 🌟 추가: 완벽한 로그아웃 로직
    public void logout(String accessToken, Long userId) {
        // 1. Redis에서 Refresh Token 삭제
        String rtkKey = "RT:" + userId;
        if (Boolean.TRUE.equals(redisTemplate.hasKey(rtkKey))) {
            redisTemplate.delete(rtkKey);
            log.info("유저 {}의 Refresh Token 삭제 완료", userId);
        }

        // 2. Access Token 남은 시간 계산 후 블랙리스트 등록
        Long expiration = jwtProvider.getExpiration(accessToken);
        redisTemplate.opsForValue()
                .set(accessToken, "logout", expiration, TimeUnit.MILLISECONDS);

        log.info("Access Token 블랙리스트 등록 완료. 남은 시간: {}ms", expiration);
    }
}

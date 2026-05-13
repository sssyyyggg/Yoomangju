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
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.util.Random;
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

    // 이메일 발송기 주입 추가
    private final JavaMailSender javaMailSender;

    @Value("${spring.mail.username}")
    private String senderEmail;

    public SignupResponseDto signup(SignupRequestDto requestDto) {

        // 이메일 전처리
        String email = requestDto.getEmail().trim().toLowerCase();

        // 중복 체크
        if (userRepository.existsByEmail(email)) {
            throw new CustomException(ErrorCode.DUPLICATE_EMAIL);
        }

        // 비밀번호 암호화
        String encodedPassword = passwordEncoder.encode(requestDto.getPassword());

        // 기본 레벨 조회
        UserLevel defaultLevel = userLevelRepository
                .findByLevelName("초보 양조자")
                .orElseThrow(() -> new CustomException(ErrorCode.INTERNAL_SERVER_ERROR));

        // 엔티티 생성
        User user = User.builder()
                .email(email)
                .password(encodedPassword)
                .nickname(requestDto.getNickname())
                .userLevel(defaultLevel)
                .currentExp(0)
                .build();

        // 저장
        User savedUser = userRepository.save(user);

        // 응답 DTO 변환
        return SignupResponseDto.builder()
                .userId(savedUser.getId())
                .email(savedUser.getEmail())
                .nickname(savedUser.getNickname())
                .build();
    }

    public LoginResponseDto login(LoginRequestDto requestDto) {

        // 이메일 전처리
        String email = requestDto.getEmail().trim().toLowerCase();

        // 사용자 조회
        User user = userRepository.findByEmail(email)
                .orElseThrow(() -> new CustomException(ErrorCode.USER_NOT_FOUND));

        // 비밀번호 검증
        if (!passwordEncoder.matches(requestDto.getPassword(), user.getPassword())) {
            throw new CustomException(ErrorCode.INVALID_PASSWORD);
        }

        // JWT 생성
        String accessToken = jwtProvider.createToken(user.getId());

        // 응답
        return LoginResponseDto.builder()
                .accessToken(accessToken)
                .userId(user.getId())
                .nickname(user.getNickname())
                .build();
    }

    public void logout(String accessToken, Long userId) {
        // Redis에서 Refresh Token 삭제
        String rtkKey = "RT:" + userId;
        if (Boolean.TRUE.equals(redisTemplate.hasKey(rtkKey))) {
            redisTemplate.delete(rtkKey);
        }

        // 2. Access Token 남은 시간 계산 후 블랙리스트 등록
        Long expiration = jwtProvider.getExpiration(accessToken);
        redisTemplate.opsForValue()
                .set(accessToken, "logout", expiration, TimeUnit.MILLISECONDS);
    }

    // 이메일 인증 코드 발송 로직 (DB 트랜잭션 분리)
    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public void sendPasswordResetCode(String email) {

        String cleanEmail = email.trim().toLowerCase();

        // 가입된 유저인지 먼저 확인
        userRepository.findByEmail(cleanEmail)
                .orElseThrow(() -> new CustomException(ErrorCode.USER_NOT_FOUND));

        // 6자리 난수 생성
        String authCode = createCode();

        // 이메일 폼 작성 및 발송
        SimpleMailMessage message = new SimpleMailMessage();
        message.setTo(cleanEmail);
        message.setFrom(senderEmail);
        message.setSubject("[Yoomang] 비밀번호 재설정 인증 코드입니다.");
        message.setText("요청하신 비밀번호 재설정 인증 코드입니다.\n\n"
                + "인증 코드: [" + authCode + "]\n\n"
                + "해당 코드는 5분간 유효합니다. 타인에게 노출하지 마세요.");

        javaMailSender.send(message);
        log.info("비밀번호 재설정 이메일 발송 완료: {}", cleanEmail);

        // Redis 저장 (TTL 5분 설정)
        String redisKey = "email:auth:" + cleanEmail;
        redisTemplate.opsForValue()
                .set(redisKey, authCode, 5, TimeUnit.MINUTES);
    }

    // 인증 코드 검증 및 비밀번호 변경 로직
    // 이건 DB 값이 바뀌어야 하니 기존 클래스의 @Transactional을 그대로 적용
    public void resetPassword(String email, String authCode, String newPassword) {

        String cleanEmail = email.trim().toLowerCase();
        String redisKey = "email:auth:" + cleanEmail;

        // Redis에서 인증 코드 조회
        String savedCode = redisTemplate.opsForValue().get(redisKey);

        // 인증 코드 검증 (코드가 없거나, 만료되었거나, 불일치할 때)
        if (savedCode == null || !savedCode.equals(authCode)) {
            throw new CustomException(ErrorCode.INVALID_AUTH_CODE);
        }

        // 사용자 조회
        User user = userRepository.findByEmail(cleanEmail)
                .orElseThrow(() -> new CustomException(ErrorCode.USER_NOT_FOUND));

        // 새 비밀번호 암호화 및 업데이트
        String encodedPassword = passwordEncoder.encode(newPassword);
        user.updatePassword(encodedPassword);

        // 검증 완료 후 보안을 위해 Redis에서 인증 코드 삭제
        redisTemplate.delete(redisKey);
    }

    // 6자리 난수 생성 도우미 메서드
    private String createCode() {
        Random random = new Random();
        StringBuilder key = new StringBuilder();
        for (int i = 0; i < 6; i++) {
            key.append(random.nextInt(10));
        }
        return key.toString();
    }
}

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
import jakarta.mail.MessagingException;
import jakarta.mail.internet.MimeMessage;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.mail.javamail.MimeMessageHelper;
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

        userRepository.findByEmail(cleanEmail)
                .orElseThrow(() -> new CustomException(ErrorCode.USER_NOT_FOUND));

        String authCode = createCode();

        try {
            // 1. MimeMessage 객체 생성
            MimeMessage mimeMessage = javaMailSender.createMimeMessage();

            // 2. Helper 객체를 사용하여 내용 구성 (인코딩 utf-8 설정)
            MimeMessageHelper helper = new MimeMessageHelper(mimeMessage, true, "utf-8");

            helper.setTo(cleanEmail);
            helper.setFrom(senderEmail);
            helper.setSubject("[Yoomang] 비밀번호 재설정 인증 코드입니다.");

            // 3. 고급스러운 HTML 템플릿 작성 (인라인 스타일 적용)
            String htmlContent =
                    "<div style=\"font-family: 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif; max-width: 600px; margin: 0 auto; padding: 40px 20px; background-color: #f0eae3; border: 1px solid #eaeaea; border-radius: 12px;\">" +
                            "  <div style=\"text-align: center; margin-bottom: 30px;\">" +
                            "    <h1 style=\"color: #432818; margin: 0; font-size: 28px; letter-spacing: -1px;\">YOOMANG</h1>" +
                            "    <p style=\"color: #888; font-size: 14px; margin-top: 5px;\">전통주 큐레이션 서비스 유망주</p>" +
                            "  </div>" +
                            "  <div style=\"background-color: #ffffff; padding: 40px 30px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.04);\">" +
                            "    <h2 style=\"color: #333; font-size: 20px; margin-top: 0;\">비밀번호 재설정 인증</h2>" +
                            "    <p style=\"color: #555; font-size: 15px; line-height: 1.6;\">안녕하세요.<br>요청하신 비밀번호 재설정 인증 코드입니다. 아래의 6자리 숫자를 진행 중인 화면에 입력해 주세요.</p>" +
                            "    <div style=\"margin: 35px 0; padding: 25px; background-color: #f8f9fa; border-radius: 6px; text-align: center; border: 1px solid #e9ecef;\">" +
                            "      <span style=\"font-size: 32px; font-weight: bold; color: #a691a7; letter-spacing: 8px;\">" + authCode + "</span>" +
                            "    </div>" +
                            "    <p style=\"color: #888; font-size: 13px; margin: 0;\">해당 코드는 5분간 유효합니다. 본인이 요청하지 않은 경우 이 메일을 무시해 주세요.</p>" +
                            "  </div>" +
                            "</div>";

            // 4. setText의 두 번째 파라미터를 true로 설정하여 HTML 형식임을 선언
            helper.setText(htmlContent, true);

            // 5. 메일 발송
            javaMailSender.send(mimeMessage);
            log.info("비밀번호 재설정 HTML 이메일 발송 완료: {}", cleanEmail);

        } catch (MessagingException e) {
            log.error("이메일 발송 중 오류 발생: {}", e.getMessage());
            throw new CustomException(ErrorCode.EMAIL_SEND_FAILED); // 적절한 커스텀 에러 코드로 변경하세요.
        }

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

package com.ssafy.yoomang.domain.user.service;

import com.ssafy.yoomang.domain.user.dto.LoginRequestDto;
import com.ssafy.yoomang.domain.user.dto.LoginResponseDto;
import com.ssafy.yoomang.domain.user.dto.SignupRequestDto;
import com.ssafy.yoomang.domain.user.dto.SignupResponseDto;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.entity.UserLevel;
import com.ssafy.yoomang.domain.user.repository.UserLevelRepository;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
import com.ssafy.yoomang.global.security.jwt.JwtProvider;
import lombok.RequiredArgsConstructor;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
@Transactional
public class AuthService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final UserLevelRepository userLevelRepository;

    private final JwtProvider jwtProvider;

    public SignupResponseDto signup(SignupRequestDto requestDto) {

        // 1. 이메일 전처리
        String email = requestDto.getEmail().trim().toLowerCase();

        // 2. 중복 체크
        if (userRepository.existsByEmail(email)) {
            throw new IllegalArgumentException("이미 존재하는 이메일입니다.");
        }

        // 3. 비밀번호 암호화
        String encodedPassword = passwordEncoder.encode(requestDto.getPassword());

        // 4. 기본 레벨 조회
        UserLevel defaultLevel = userLevelRepository
                .findByLevelName("초보 양조자")
                .orElseThrow(() -> new IllegalStateException("기본 레벨이 존재하지 않습니다."));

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
                .orElseThrow(() -> new IllegalArgumentException("존재하지 않는 이메일입니다."));

        // 3. 비밀번호 검증
        if (!passwordEncoder.matches(requestDto.getPassword(), user.getPassword())) {
            throw new IllegalArgumentException("비밀번호가 일치하지 않습니다.");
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
}

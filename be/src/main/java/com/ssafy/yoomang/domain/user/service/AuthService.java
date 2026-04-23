package com.ssafy.yoomang.domain.user.service;

import com.ssafy.yoomang.domain.user.dto.SignupRequestDto;
import com.ssafy.yoomang.domain.user.dto.SignupResponseDto;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.entity.UserLevel;
import com.ssafy.yoomang.domain.user.repository.UserLevelRepository;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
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

    public SignupResponseDto signup(SignupRequestDto requestDto) {

        // 1. 이메일 전처리
        String email = requestDto.getEmail().trim().toLowerCase();

        // 2. 중복 체크
        if (userRepository.existsByEmail(email)) {
            throw new IllegalArgumentException("이미 존재하는 이메일입니다.");
        }

        // 3. 비밀번호 암호화
        String encodedPassword = passwordEncoder.encode(requestDto.getPassword());

        // 4. 기본 레벨 조회 (예: level_id = 1)
        UserLevel defaultLevel = userLevelRepository.findById(1L)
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
}

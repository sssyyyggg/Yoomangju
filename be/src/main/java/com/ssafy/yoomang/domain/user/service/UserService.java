package com.ssafy.yoomang.domain.user.service;

import com.ssafy.yoomang.domain.user.dto.response.UserResponseDto;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.entity.UserLevel;
import com.ssafy.yoomang.domain.user.repository.UserLevelRepository;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Slf4j
@Service
@RequiredArgsConstructor
public class UserService {

    private final UserRepository userRepository;
    private final UserLevelRepository userLevelRepository;

    // --- [내 정보 상세 조회] ---
    @Transactional(readOnly = true)
    public UserResponseDto getMyInfo(Long userId) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new RuntimeException("사용자를 찾을 수 없습니다."));
        return UserResponseDto.from(user);
    }

    // --- [기존 경험치 로직 (유지)] ---
    @Transactional
    public void gainBrewingExp(Long userId) {
        User user = userRepository.findById(userId).orElseThrow();

        user.addExp(10);
        log.info("User {} gained 10 EXP. Current EXP: {}", userId, user.getCurrentExp());

        UserLevel appropriateLevel = userLevelRepository
                .findFirstByRequiredExpLessThanEqualOrderByRequiredExpDesc(user.getCurrentExp())
                .orElseThrow();

        if (!user.getUserLevel().getId().equals(appropriateLevel.getId())) {
            user.levelUp(appropriateLevel);
            log.info("🎉 User {} leveled up to {}!", userId, appropriateLevel.getLevelName());
        }
    }
}
package com.ssafy.yoomang.domain.user.service;

import com.ssafy.yoomang.domain.user.dto.request.UserUpdateRequestDto;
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

    @Transactional(readOnly = true)
    public UserResponseDto getMyInfo(Long userId) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new RuntimeException("사용자를 찾을 수 없습니다."));
        return UserResponseDto.from(user);
    }

    @Transactional // 🌟 닉네임 수정 기능 부활
    public UserResponseDto updateMyInfo(Long userId, UserUpdateRequestDto requestDto) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new RuntimeException("사용자를 찾을 수 없습니다."));

        user.updateNickname(requestDto.getNickname());
        return UserResponseDto.from(user);
    }

    @Transactional
    public void gainBrewingExp(Long userId) {
        User user = userRepository.findById(userId).orElseThrow();
        user.addExp(10);
        UserLevel appropriateLevel = userLevelRepository
                .findFirstByRequiredExpLessThanEqualOrderByRequiredExpDesc(user.getCurrentExp())
                .orElseThrow();

        if (!user.getUserLevel().getId().equals(appropriateLevel.getId())) {
            user.levelUp(appropriateLevel);
            log.info("🎉 User {} leveled up to {}!", userId, appropriateLevel.getLevelName());
        }
    }
}
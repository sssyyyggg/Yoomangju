package com.ssafy.yoomang.domain.user.service;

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

    @Transactional
    public void gainBrewingExp(Long userId) {
        User user = userRepository.findById(userId).orElseThrow();

        // 1. 양조 완료 보상 경험치 10 획득
        user.addExp(10);
        log.info("User {} gained 10 EXP. Current EXP: {}", userId, user.getCurrentExp());

        // 2. 현재 경험치에 걸맞은 '적정 레벨' 조회
        UserLevel appropriateLevel = userLevelRepository
                .findFirstByRequiredExpLessThanEqualOrderByRequiredExpDesc(user.getCurrentExp())
                .orElseThrow();

        // 3. 만약 현재 유저의 레벨과, 새로 계산된 적정 레벨이 다르다면? (레벨업 발생!)
        if (!user.getUserLevel().getId().equals(appropriateLevel.getId())) {
            user.levelUp(appropriateLevel);
            log.info("🎉 User {} leveled up to {}!", userId, appropriateLevel.getLevelName());
            // TODO: 나중에 여기에 알림(Notification) 로직을 추가하면 완벽합니다!
        }
    }
}
package com.ssafy.yoomang.global.init;

import com.ssafy.yoomang.domain.user.entity.UserLevel;
import com.ssafy.yoomang.domain.user.repository.UserLevelRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Component;

import java.util.List;

@Component
@RequiredArgsConstructor
public class UserLevelInitializer implements ApplicationRunner {

    private final UserLevelRepository userLevelRepository;

    @Override
    public void run(ApplicationArguments args) {

        // 이미 데이터 있으면 실행 안 함
        if (userLevelRepository.count() > 0) {
            return;
        }

        List<UserLevel> levels = List.of(
                UserLevel.builder().levelName("초보 양조자").requiredExp(0).build(),
                UserLevel.builder().levelName("견습 양조자").requiredExp(100).build(),
                UserLevel.builder().levelName("숙련 양조자").requiredExp(300).build(),
                UserLevel.builder().levelName("장인 양조자").requiredExp(700).build()
        );

        userLevelRepository.saveAll(levels);
    }
}
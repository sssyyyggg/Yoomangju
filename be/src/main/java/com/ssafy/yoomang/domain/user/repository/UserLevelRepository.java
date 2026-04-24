package com.ssafy.yoomang.domain.user.repository;

import com.ssafy.yoomang.domain.user.entity.UserLevel;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface UserLevelRepository extends JpaRepository<UserLevel, Long> {
    Optional<UserLevel> findByLevelName(String levelName);

    // 내 경험치(exp) 이하의 요구치(requiredExp)를 가진 레벨 중, 요구치가 가장 높은(내림차순) 1개를 가져옴
    // 예) 내 경험치가 110이면 -> 100(견습), 0(초보) 검색 -> 내림차순 1등인 '견습(100)' 반환!
    Optional<UserLevel> findFirstByRequiredExpLessThanEqualOrderByRequiredExpDesc(Integer exp);
}

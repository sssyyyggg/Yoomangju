package com.ssafy.yoomang.domain.user.repository;

import com.ssafy.yoomang.domain.user.entity.UserLevel;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface UserLevelRepository extends JpaRepository<UserLevel, Long> {
    Optional<UserLevel> findByLevelName(String levelName);
}

package com.ssafy.yoomang.domain.user.repository;

import com.ssafy.yoomang.domain.user.entity.UserLevel;
import org.springframework.data.jpa.repository.JpaRepository;

public interface UserLevelRepository extends JpaRepository<UserLevel, Long> {
}

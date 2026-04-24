package com.ssafy.yoomang.domain.brewing.repository;

import com.ssafy.yoomang.domain.brewing.entity.BrewingLog;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List; // 🌟 Collection 대신 List 임포트!

public interface BrewingLogRepository extends JpaRepository<BrewingLog, Long> {

    // 🌟 반환 타입을 List<BrewingLog>로 변경!
    List<BrewingLog> findAllByUserIdOrderByCreatedAtDesc(Long userId);

}
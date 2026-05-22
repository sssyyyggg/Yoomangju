package com.ssafy.yoomang.domain.brewing.repository;

import com.ssafy.yoomang.domain.brewing.entity.BrewingLog;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List; // 🌟 Collection 대신 List 임포트!

public interface BrewingLogRepository extends JpaRepository<BrewingLog, Long> {

    List<BrewingLog> findAllByUserIdOrderByCreatedAtDesc(Long userId);

}
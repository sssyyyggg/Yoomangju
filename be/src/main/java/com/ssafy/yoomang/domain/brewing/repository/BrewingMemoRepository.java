package com.ssafy.yoomang.domain.brewing.repository;

import com.ssafy.yoomang.domain.brewing.entity.BrewingMemo;
import org.springframework.data.jpa.repository.JpaRepository;

public interface BrewingMemoRepository extends JpaRepository<BrewingMemo, Long> {
}
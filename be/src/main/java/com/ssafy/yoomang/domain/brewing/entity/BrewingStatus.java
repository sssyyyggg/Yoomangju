package com.ssafy.yoomang.domain.brewing.entity;

import lombok.AllArgsConstructor;
import lombok.Getter;

@Getter
@AllArgsConstructor
public enum BrewingStatus {
    IN_PROGRESS, // 진행 중
    COMPLETED,   // 완료
}

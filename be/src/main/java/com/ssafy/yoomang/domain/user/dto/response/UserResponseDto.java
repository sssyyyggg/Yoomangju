package com.ssafy.yoomang.domain.user.dto.response;

import com.ssafy.yoomang.domain.user.entity.User;
import lombok.Builder;
import lombok.Getter;

@Getter
@Builder
public class UserResponseDto {
    private Long userId;
    private String email;

    // 영관님의 레벨업 시스템 데이터
    private String levelName;
    private Integer currentExp;
    private Long lastLogId;

    public static UserResponseDto from(User user) {
        return UserResponseDto.builder()
                .userId(user.getId())
                .email(user.getEmail())
                .levelName(user.getUserLevel().getLevelName())
                .currentExp(user.getCurrentExp())
                .lastLogId(user.getLastLogId())
                .build();
    }
}
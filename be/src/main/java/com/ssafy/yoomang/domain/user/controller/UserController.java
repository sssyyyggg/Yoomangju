package com.ssafy.yoomang.domain.user.controller;

import com.ssafy.yoomang.domain.user.dto.response.UserResponseDto;
import com.ssafy.yoomang.domain.user.service.UserService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/users")
@RequiredArgsConstructor
@Tag(name = "유저 API", description = "내 정보 조회 API")
public class UserController {

    private final UserService userService;

    @GetMapping("/me")
    @Operation(summary = "내 정보 상세조회")
    public ApiResponse<UserResponseDto> getMyInfo(
            @AuthenticationPrincipal UserDetails userDetails,
            @RequestHeader(value = "X-User-Id", defaultValue = "1") Long userId
    ) {
        // 실제 운영 시 주석 해제하여 토큰의 PK 사용
        // if (userDetails != null) userId = Long.parseLong(userDetails.getUsername());

        return ApiResponse.success(userService.getMyInfo(userId));
    }
}
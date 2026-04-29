package com.ssafy.yoomang.domain.user.controller;

import com.ssafy.yoomang.domain.user.dto.UserResponseDto;
import com.ssafy.yoomang.domain.user.dto.request.UserUpdateRequestDto;
import com.ssafy.yoomang.domain.user.service.UserService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/users")
@RequiredArgsConstructor
@Tag(name = "유저 API", description = "내 정보 조회 및 수정 API")
public class UserController {

    private final UserService userService;

    @GetMapping("/me")
    @Operation(summary = "내 정보 상세조회")
    public ApiResponse<UserResponseDto> getMyInfo(
            @AuthenticationPrincipal UserDetails userDetails,
            @RequestHeader(value = "X-User-Id", defaultValue = "1") Long userId
    ) {
        // if (userDetails != null) userId = Long.parseLong(userDetails.getUsername());
        return ApiResponse.success(userService.getMyInfo(userId));
    }

    @PatchMapping("/me") // 🌟 닉네임 수정 API 부활
    @Operation(summary = "회원정보 수정")
    public ApiResponse<UserResponseDto> updateMyInfo(
            @AuthenticationPrincipal UserDetails userDetails,
            @RequestHeader(value = "X-User-Id", defaultValue = "1") Long userId,
            @RequestBody UserUpdateRequestDto requestDto
    ) {
        // if (userDetails != null) userId = Long.parseLong(userDetails.getUsername());
        return ApiResponse.success(userService.updateMyInfo(userId, requestDto));
    }
}
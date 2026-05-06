package com.ssafy.yoomang.domain.brewing.controller;

import com.ssafy.yoomang.domain.brewing.dto.request.BrewingLogRequest;
import com.ssafy.yoomang.domain.brewing.dto.response.BrewingLogResponse;
import com.ssafy.yoomang.domain.brewing.service.BrewingLogService;
import com.ssafy.yoomang.global.util.ApiResponse; // 🌟 import 추가
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@Tag(name = "양조 일지 API")
@RestController
@RequestMapping("/api/log")
@RequiredArgsConstructor
public class BrewingLogController {

    private final BrewingLogService brewingLogService;

    @Operation(summary = "양조 일지 생성")
    @PostMapping("/regist")
    public ApiResponse<BrewingLogResponse> create(@AuthenticationPrincipal Long userId,
                                                  @Valid @RequestBody BrewingLogRequest request) {
        return ApiResponse.success(brewingLogService.createLog(userId, request));
    }

    @Operation(summary = "양조 일지 목록 조회")
    @GetMapping("/list")
    public ApiResponse<List<BrewingLogResponse>> getMyLogs(@AuthenticationPrincipal Long userId) {
        return ApiResponse.success(brewingLogService.getMyLogs(userId));
    }

    @Operation(summary = "양조 일지 상세 조회")
    @GetMapping("/{logId}")
    public ApiResponse<BrewingLogResponse> getDetail(@AuthenticationPrincipal Long userId,
                                                     @PathVariable Long logId) {
        return ApiResponse.success(brewingLogService.getLogDetail(userId, logId));
    }

    @Operation(summary = "양조 일지 수정")
    @PatchMapping("/{logId}")
    public ApiResponse<BrewingLogResponse> update(@AuthenticationPrincipal Long userId,
                                                  @PathVariable Long logId,
                                                  @RequestBody BrewingLogRequest request) {
        return ApiResponse.success(brewingLogService.updateLog(userId, logId, request));
    }

    @Operation(summary = "양조 일지 삭제")
    @DeleteMapping("/{logId}")
    public ApiResponse<Void> delete(@AuthenticationPrincipal Long userId,
                                    @PathVariable Long logId) {
        brewingLogService.deleteLog(userId, logId);
        // 🌟 삭제 완료 시 메시지만 전달
        return ApiResponse.success("양조 일지가 성공적으로 삭제되었습니다.");
    }
}
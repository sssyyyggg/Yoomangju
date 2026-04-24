package com.ssafy.yoomang.domain.brewing.controller;

import com.ssafy.yoomang.domain.brewing.dto.request.BrewingLogRequest;
import com.ssafy.yoomang.domain.brewing.dto.response.BrewingLogResponse;
import com.ssafy.yoomang.domain.brewing.service.BrewingLogService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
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
    public ResponseEntity<BrewingLogResponse> create(@AuthenticationPrincipal Long userId,
                                                     @Valid @RequestBody BrewingLogRequest request) {
        return ResponseEntity.ok(brewingLogService.createLog(userId, request));
    }

    @Operation(summary = "양조 일지 목록 조회")
    @GetMapping("/list")
    public ResponseEntity<List<BrewingLogResponse>> getMyLogs(@AuthenticationPrincipal Long userId) {
        return ResponseEntity.ok(brewingLogService.getMyLogs(userId));
    }

    @Operation(summary = "양조 일지 상세 조회")
    @GetMapping("/{logId}")
    public ResponseEntity<BrewingLogResponse> getDetail(@AuthenticationPrincipal Long userId,
                                                        @PathVariable Long logId) {
        return ResponseEntity.ok(brewingLogService.getLogDetail(userId, logId));
    }

    @Operation(summary = "양조 일지 수정")
    @PatchMapping("/{logId}")
    public ResponseEntity<BrewingLogResponse> update(@AuthenticationPrincipal Long userId,
                                                     @PathVariable Long logId,
                                                     @RequestBody BrewingLogRequest request) {
        return ResponseEntity.ok(brewingLogService.updateLog(userId, logId, request));
    }

    @Operation(summary = "양조 일지 삭제")
    @DeleteMapping("/{logId}")
    public ResponseEntity<Void> delete(@AuthenticationPrincipal Long userId,
                                       @PathVariable Long logId) {
        brewingLogService.deleteLog(userId, logId);
        return ResponseEntity.noContent().build();
    }
}
package com.ssafy.yoomang.domain.chat.controller;

import com.ssafy.yoomang.domain.chat.dto.request.ChatbotRequestDto;
import com.ssafy.yoomang.domain.chat.dto.response.ChatbotResponseDto;
import com.ssafy.yoomang.domain.chat.service.ChatbotService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/recipes")
@RequiredArgsConstructor
@Tag(name = "챗봇 API", description = "AI 기반 전통주 챗봇 API")
public class ChatbotController {

    private final ChatbotService chatbotService;

    @PostMapping("/chatbot")
    @Operation(summary = "챗봇 질의응답")
    public ApiResponse<ChatbotResponseDto> askChatbot(
            @RequestBody @Valid ChatbotRequestDto request,
            @AuthenticationPrincipal UserDetails userDetails, // 🌟 이 부분 유지
            @RequestHeader(value = "X-User-Id", defaultValue = "1") Long userId // 🌟 로컬 테스트용
    ) {
        // 실제 배포 시 사용할 로직 (현재는 주석 처리)
        // if (userDetails != null) {
        //     userId = Long.parseLong(userDetails.getUsername());
        // }

        // AI 서버로 중계하고 결과를 DB에 저장하는 로직 호출
        ChatbotResponseDto response = chatbotService.routeAndRespond(request, userId);
        return ApiResponse.success(response);
    }
}
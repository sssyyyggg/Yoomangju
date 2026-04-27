package com.ssafy.yoomang.domain.chat.controller;

import com.ssafy.yoomang.domain.chat.dto.request.ChatbotRequestDto;
import com.ssafy.yoomang.domain.chat.dto.response.ChatbotResponseDto;
import com.ssafy.yoomang.domain.chat.service.ChatbotRouterService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/recipes") // 명세서 기준 Base URL
@RequiredArgsConstructor
@Tag(name = "챗봇 API", description = "룰베이스 및 AI 기반 전통주 챗봇 API")
public class ChatbotController {

    private final ChatbotRouterService chatbotRouterService;

    @PostMapping("/chatbot")
    @Operation(summary = "챗봇 질의응답")
    public ApiResponse<ChatbotResponseDto> askChatbot(
            @RequestBody @Valid ChatbotRequestDto request,
            // @AuthenticationPrincipal org.springframework.security.core.userdetails.UserDetails userDetails 잠깐 지우기!!
            @RequestHeader(value = "X-User-Id", defaultValue = "1") Long userId // 테스트용임!!
    ) {
        // JWT 필터에서 유저 PK(Long)를 String으로 변환해서 넣었을 경우, 다시 Long으로 파싱 // 잠깐 지우기!!
        //Long userId = Long.parseLong(userDetails.getUsername());

        ChatbotResponseDto response = chatbotRouterService.routeAndRespond(request, userId);
        return ApiResponse.success(response);
    }
}
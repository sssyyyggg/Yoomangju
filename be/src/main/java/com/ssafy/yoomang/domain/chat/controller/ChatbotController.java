package com.ssafy.yoomang.domain.chat.controller;

import com.ssafy.yoomang.domain.chat.dto.request.ChatSessionUpdateRequestDto;
import com.ssafy.yoomang.domain.chat.dto.request.ChatbotAskRequestDto;
import com.ssafy.yoomang.domain.chat.dto.response.ChatMessageResponseDto;
import com.ssafy.yoomang.domain.chat.dto.response.ChatSessionListResponseDto;
import com.ssafy.yoomang.domain.chat.service.ChatbotService;
import com.ssafy.yoomang.global.exception.CustomException;
import com.ssafy.yoomang.global.exception.ErrorCode;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/chats")
@RequiredArgsConstructor
@Tag(name = "챗봇(Chat) API", description = "AI 기반 전통주 추천 챗봇과의 대화방 목록 조회 및 질의응답을 관리하는 API입니다.")
public class ChatbotController {

    private final ChatbotService chatbotService;

    // 공통 로그인 검증 메서드 (재사용성을 위해)
    private void validateLoginUser(Long userId) {
        if (userId == null) {
            throw new CustomException(ErrorCode.UNAUTHORIZED); // 401 에러
        }
    }

    // 채팅방 목록 조회
    @GetMapping
    @Operation(
            summary = "채팅방 목록 조회",
            description = "화면 좌측 사이드바 등에 표시될 사용자의 전체 채팅방 목록을 최신순으로 조회합니다."
    )
    @ApiResponses(value = {
            @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "200", description = "목록 조회 성공")
    })
    public ApiResponse<List<ChatSessionListResponseDto>> getSessionList(
            @Parameter(hidden = true) @AuthenticationPrincipal Long userId //  프론트에서 안 보이게 숨김 처리
    ) {
        validateLoginUser(userId); // 로그인 체크 여부
        return ApiResponse.success(chatbotService.getSessionList(userId));
    }


    // 채팅 기록 조회 (무한 스크롤)
    @GetMapping("/{sessionId}/messages")
    @Operation(
            summary = "채팅 기록 조회 (무한 스크롤)",
            description = "특정 채팅방 내부에 진입했을 때 대화 내역을 불러옵니다.<br>" +
                    "무한 스크롤을 위해 가장 상단에 있는 **마지막 메시지의 ID**를 `cursorId`로 넘겨주세요.<br>" +
                    " *처음 방에 입장했을 때는 `cursorId`를 비워두시면 가장 최근 20개의 메시지를 불러옵니다.*"
    )
    public ApiResponse<List<ChatMessageResponseDto>> getMessages(
            @Parameter(description = "조회할 채팅방의 고유 ID (UUID)", required = true) @AuthenticationPrincipal Long userId,
            @PathVariable String sessionId,

            @Parameter(description = "무한 스크롤 기준점: 화면 맨 위에 보이는 가장 오래된 메시지의 ID (처음엔 생략 가능)")
            @RequestParam(required = false) String cursorId
    ) {
        validateLoginUser(userId);
        return ApiResponse.success(chatbotService.getMessages(userId, sessionId, cursorId));
    }


    // 질문 전송 (첫 질문 시 자동 생성)
    @PostMapping("/ask")
    @Operation(
            summary = "AI 챗봇에게 질문 전송 (첫 질문 시 채팅방 자동 생성)",
            description = "사용자가 입력한 질문을 AI 서버(FastAPI)로 전송합니다.<br>" +
                    " **첫 질문일 경우:** `sessionId`를 생략하거나 `null`로 보내면 자동으로 채팅방이 생성되어 응답에 새 `sessionId`가 포함되어 돌아옵니다.<br>" +
                    " **이후 질문일 경우:** 응답으로 받았던 `sessionId`를 요청 본문(body)에 넣어서 보내주세요."
    )
    public ApiResponse<ChatMessageResponseDto> askChatbot(
            @Parameter(hidden = true) @AuthenticationPrincipal Long userId,
            @Valid @RequestBody ChatbotAskRequestDto request
    ) {
        validateLoginUser(userId);
        // 경로 변수(PathVariable) 없이 DTO로만 처리합니다.
        return ApiResponse.success(chatbotService.askChatbot(userId, request));
    }

    @DeleteMapping("/{sessionId}")
    @Operation(
            summary = "채팅방 삭제 (Soft Delete)",
            description = "특정 채팅방을 삭제 처리합니다. 실제 DB에서 삭제되지 않고 상태값만 변경되어 목록에서 사라집니다."
    )
    public ApiResponse<Void> deleteSession(
            @Parameter(hidden = true) @AuthenticationPrincipal Long userId,
            @PathVariable String sessionId
    ) {
        validateLoginUser(userId);
        chatbotService.deleteSession(userId, sessionId);
        return ApiResponse.success("채팅방이 성공적으로 삭제되었습니다.");
    }

    @PatchMapping("/{sessionId}/title")
    @Operation(
            summary = "채팅방 제목 수정",
            description = "특정 채팅방의 이름을 변경합니다."
    )
    public ApiResponse<ChatSessionListResponseDto> updateSessionTitle(
            @Parameter(hidden = true) @AuthenticationPrincipal Long userId,
            @PathVariable String sessionId,
            @Valid @RequestBody ChatSessionUpdateRequestDto request
    ) {
        validateLoginUser(userId);
        return ApiResponse.success(chatbotService.updateSessionTitle(userId, sessionId, request.getTitle()));
    }
}
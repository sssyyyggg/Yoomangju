package com.ssafy.yoomang.domain.chat.service;

// 🌟 [수정된 부분 1] 새롭게 분리한 Request / Response DTO 임포트
import com.ssafy.yoomang.domain.chat.dto.request.ChatbotAskRequestDto;
import com.ssafy.yoomang.domain.chat.dto.request.FastApiChatRequestDto;
import com.ssafy.yoomang.domain.chat.dto.response.ChatMessageResponseDto;
import com.ssafy.yoomang.domain.chat.dto.response.ChatSessionListResponseDto;
import com.ssafy.yoomang.domain.chat.dto.response.FastApiChatResponseDto;

import com.ssafy.yoomang.domain.chat.entity.ChatSession;
import com.ssafy.yoomang.domain.chat.entity.mongo.ChatMessage;
import com.ssafy.yoomang.domain.chat.repository.ChatSessionRepository;

// 🌟 [수정된 부분 2] ChatHistoryRepository 대신 ChatMessageRepository 사용
import com.ssafy.yoomang.domain.chat.repository.mongo.ChatMessageRepository;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestTemplate;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class ChatbotService {

    private final ChatSessionRepository chatSessionRepository;
    private final ChatMessageRepository chatMessageRepository; // 🌟 ChatHistory 대체
    private final UserRepository userRepository;

    // 빈 등록된 RestTemplate이 있다면 생성자 주입을 받는 것이 더 좋지만, 현재 구조 유지
    private final RestTemplate restTemplate = new RestTemplate();

    // 🌟 [추가된 기능 1] 채팅방 생성 (MySQL 전용)
    @Transactional
    public String createSession(Long userId) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new IllegalArgumentException("사용자를 찾을 수 없습니다."));

        ChatSession newSession = ChatSession.builder()
                .sessionId(UUID.randomUUID().toString())
                .user(user)
                .title("새로운 대화")
                .lastMessagePreview("대화를 시작해보세요.")
                .build();

        chatSessionRepository.save(newSession);
        return newSession.getSessionId();
    }

    // 🌟 [추가된 기능 2] 채팅방 목록 조회 (MySQL 전용)
    @Transactional(readOnly = true)
    public List<ChatSessionListResponseDto> getSessionList(Long userId) {
        // TODO: 향후 레포지토리에 findByUser_IdOrderByUpdatedAtDesc 쿼리 메서드 추가 권장
        List<ChatSession> sessions = chatSessionRepository.findAll();

        return sessions.stream().map(session -> ChatSessionListResponseDto.builder()
                .sessionId(session.getSessionId())
                .title(session.getTitle())
                .lastMessagePreview(session.getLastMessagePreview())
                .updatedAt(session.getUpdatedAt())
                .build()
        ).collect(Collectors.toList());
    }

    // 🌟 [추가된 기능 3] 무한 스크롤 커서 페이징 조회 (MongoDB 전용)
    @Transactional(readOnly = true)
    public List<ChatMessageResponseDto> getMessages(String sessionId, String cursorId) {
        List<ChatMessage> messages;

        if (cursorId == null || cursorId.isEmpty()) {
            // 첫 진입 시 가장 최근 메시지 조회
            messages = chatMessageRepository.findTop20BySessionIdOrderByIdDesc(sessionId);
        } else {
            // 스크롤 시 커서 기준 이전 메시지 조회
            messages = chatMessageRepository.findTop20BySessionIdAndIdLessThanOrderByIdDesc(sessionId, cursorId);
        }

        return messages.stream().map(msg -> ChatMessageResponseDto.builder()
                .messageId(msg.getId())
                .role(msg.getRole())
                .content(msg.getContent())
                .timestamp(msg.getTimestamp())
                .relatedRecipeIds(msg.getRelatedRecipeIds())
                .build()
        ).collect(Collectors.toList());
    }

    // 🌟 [수정된 부분 3] 기존 routeAndRespond를 대체하는 핵심 메인 로직
    // 🌟 [수정된 부분] 2번 패턴: 세션이 없으면 즉석에서 만들고, 바로 FastAPI로 전송!
    @Transactional
    public ChatMessageResponseDto askChatbot(Long userId, ChatbotAskRequestDto request) {
        String sessionId = request.getSessionId();
        ChatSession chatSession;
        String userQuestion = request.getQuestion();

        // 1. 세션 ID가 비어있으면 즉시 "새 채팅방" 생성 (Lazy Creation)
        if (sessionId == null || sessionId.trim().isEmpty()) {
            sessionId = UUID.randomUUID().toString(); // 방금 만든 따끈따끈한 ID!

            User user = userRepository.findById(userId)
                    .orElseThrow(() -> new IllegalArgumentException("사용자를 찾을 수 없습니다."));

            chatSession = ChatSession.builder()
                    .sessionId(sessionId)
                    .user(user)
                    .title(userQuestion.length() > 15 ? userQuestion.substring(0, 15) + "..." : userQuestion)
                    .lastMessagePreview("")
                    .messageCount(0)
                    .build();
            chatSessionRepository.save(chatSession);
        } else {
            // 이미 방이 있다면 기존 방 불러오기
            chatSession = chatSessionRepository.findById(sessionId)
                    .orElseThrow(() -> new IllegalArgumentException("유효하지 않은 세션입니다."));
        }

        // 2. 유저의 질문을 몽고DB에 저장 (위에서 생성한 sessionId 사용)
        ChatMessage userMessage = ChatMessage.builder()
                .sessionId(sessionId)
                .userId(userId)
                .role("user")
                .content(userQuestion)
                .timestamp(LocalDateTime.now())
                .build();
        chatMessageRepository.save(userMessage);

        // 3. 🚀 FastAPI 호출! (방금 생성한 sessionId가 즉시 넘어감)
        FastApiChatResponseDto aiResponse = callFastApi(sessionId, userQuestion);

        // 4. AI 답변 몽고DB 저장
        ChatMessage aiMessage = ChatMessage.builder()
                .sessionId(sessionId)
                .userId(userId)
                .role("assistant")
                .content(aiResponse.getAnswer())
                .timestamp(LocalDateTime.now())
                .relatedRecipeIds(aiResponse.getReferenceRecipeIds())
                .build();
        chatMessageRepository.save(aiMessage);

        // 5. 채팅방(MySQL) 요약 및 메시지 카운트 업데이트
        chatSession.updateSessionSummary(aiResponse.getAnswer());
        chatSessionRepository.save(chatSession);

        // 6. 🌟 프론트엔드에게 새로 만들어진 sessionId와 응답 내용을 반환
        return ChatMessageResponseDto.builder()
                .sessionId(sessionId) // 프론트는 이걸 받아서 다음 질문 때 써야 함!
                .messageId(aiMessage.getId())
                .role(aiMessage.getRole())
                .content(aiMessage.getContent())
                .timestamp(aiMessage.getTimestamp())
                .relatedRecipeIds(aiMessage.getRelatedRecipeIds())
                .build();
    }

    // 🌟 [수정된 부분 4] Map 타입 통신을 버리고, 객체(DTO) 기반의 안전한 통신으로 변경
    private FastApiChatResponseDto callFastApi(String sessionId, String question) {
        try {
            // Docker 환경: http://yoomang-fastapi:8000/api/ai/route
            // 로컬 테스트 환경: http://127.0.0.1:8000/api/ai/route
            String aiServerUrl = "http://127.0.0.1:8000/api/v1/chat";

            // Map 대신 명확한 Request DTO 사용
            FastApiChatRequestDto requestDto = new FastApiChatRequestDto(sessionId, question);

            // Map 대신 명확한 Response DTO로 파싱
            return restTemplate.postForObject(aiServerUrl, requestDto, FastApiChatResponseDto.class);

        } catch (Exception e) {
            log.error("AI 서버(FastAPI) 통신 중 오류 발생: ", e);
            throw new RuntimeException("AI 챗봇 서버와 통신할 수 없습니다. 잠시 후 다시 시도해주세요.");
        }
    }
}
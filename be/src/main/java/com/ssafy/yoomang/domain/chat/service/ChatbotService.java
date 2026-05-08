package com.ssafy.yoomang.domain.chat.service;

// 🌟 [수정된 부분 1] 새롭게 분리한 Request / Response DTO 임포트

import com.ssafy.yoomang.domain.chat.dto.request.ChatbotAskRequestDto;
import com.ssafy.yoomang.domain.chat.dto.request.FastApiChatRequestDto;
import com.ssafy.yoomang.domain.chat.dto.response.ChatMessageResponseDto;
import com.ssafy.yoomang.domain.chat.dto.response.ChatSessionListResponseDto;
import com.ssafy.yoomang.domain.chat.dto.response.FastApiApiResponse;
import com.ssafy.yoomang.domain.chat.dto.response.FastApiChatResponseDto;
import com.ssafy.yoomang.domain.chat.entity.ChatSession;
import com.ssafy.yoomang.domain.chat.entity.mongo.ChatMessage;
import com.ssafy.yoomang.domain.chat.repository.ChatSessionRepository;
import com.ssafy.yoomang.domain.chat.repository.mongo.ChatMessageRepository;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
import com.ssafy.yoomang.global.exception.CustomException;
import com.ssafy.yoomang.global.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpMethod;
import org.springframework.http.ResponseEntity;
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

    // 채팅방 생성 (MySQL 전용) -> 첫 채팅시 채팅방 생성이기에 사용하지 않음
//    @Transactional
//    public String createSession(Long userId) {
//        User user = userRepository.findById(userId)
//                .orElseThrow(() -> new IllegalArgumentException("사용자를 찾을 수 없습니다."));
//
//        ChatSession newSession = ChatSession.builder()
//                .sessionId(UUID.randomUUID().toString())
//                .user(user)
//                .title("새로운 대화")
//                .lastMessagePreview("대화를 시작해보세요.")
//                .build();
//
//        chatSessionRepository.save(newSession);
//        return newSession.getSessionId();
//    }

    // 채팅방 목록 조회 (MySQL 전용)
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

    // 무한 스크롤 커서 페이징 조회 (MongoDB 전용)
    @Transactional(readOnly = true)
    public List<ChatMessageResponseDto> getMessages(Long userId, String sessionId, String cursorId) {

        // 1. 방이 존재하는지 확인
        ChatSession session = chatSessionRepository.findById(sessionId)
                .orElseThrow(() -> new CustomException(ErrorCode.CHAT_SESSION_NOT_FOUND));

        // 2. 남의 방인지 소유권 검증
        if (!session.getUser().getId().equals(userId)) {
            throw new CustomException(ErrorCode.FORBIDDEN_ACCESS); // 403 권한 없음
        }

        // 3. 메시지 조회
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

    // 2번 패턴: 세션이 없으면 즉석에서 만들고, 바로 FastAPI로 전송!
    @Transactional
    public ChatMessageResponseDto askChatbot(Long userId, ChatbotAskRequestDto request) {
        String sessionId = request.getSessionId();
        ChatSession chatSession;
        String userQuestion = request.getQuestion();

        // 1. 세션 ID가 비어있으면 즉시 "새 채팅방" 생성 (Lazy Creation)
        if (sessionId == null || sessionId.trim().isEmpty()) {
            sessionId = UUID.randomUUID().toString(); // 방금 만든 따끈따끈한 ID!

            User user = userRepository.findById(userId)
                    .orElseThrow(() -> new CustomException(ErrorCode.USER_NOT_FOUND)); // 사용자가 없을때

            chatSession = ChatSession.builder()
                    .sessionId(sessionId)
                    .user(user)
                    .title(userQuestion.length() > 15 ? userQuestion.substring(0, 15) + "..." : userQuestion)
                    .lastMessagePreview("")
                    .messageCount(0)
                    .build();
            chatSessionRepository.save(chatSession);
        } else {
            // 메세지 요청시 이미 방이 있다면 기존 방 불러오기
            chatSession = chatSessionRepository.findById(sessionId)
                    .orElseThrow(() -> new CustomException(ErrorCode.CHAT_SESSION_NOT_FOUND));

            // 다른 사용자의 방에 요청하는 것인지 소유권 검증
            if (!chatSession.getUser().getId().equals(userId)) {
                throw new CustomException(ErrorCode.FORBIDDEN_ACCESS);
            }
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

        // 3. FastAPI 호출 (방금 생성한 sessionId가 즉시 넘어감)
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

        // 6. 프론트엔드에게 새로 만들어진 sessionId와 응답 내용을 반환
        return ChatMessageResponseDto.builder()
                .sessionId(sessionId) // 프론트는 이걸 받아서 다음 질문 때 써야 함!
                .messageId(aiMessage.getId())
                .role(aiMessage.getRole())
                .content(aiMessage.getContent())
                .timestamp(aiMessage.getTimestamp())
                .relatedRecipeIds(aiMessage.getRelatedRecipeIds())
                .build();
    }

    // Map 타입 통신을 버리고, 객체(DTO) 기반의 안전한 통신으로 변경
    private FastApiChatResponseDto callFastApi(String sessionId, String question) {
        String aiServerUrl = "http://localhost:8000/ai/api/v1/chat";
        FastApiChatRequestDto requestDto = new FastApiChatRequestDto(sessionId, question);

        try {
            // FastAPI의 공통 규격인 FastApiApiResponse 타입으로 먼저 받습니다.
            // 성공 시 data 안에 FastApiChatResponseDto 가 들어있게 됩니다.
            var responseType = new ParameterizedTypeReference<FastApiApiResponse<FastApiChatResponseDto>>() {};

            ResponseEntity<FastApiApiResponse<FastApiChatResponseDto>> responseEntity =
                    restTemplate.exchange(
                            aiServerUrl,
                            HttpMethod.POST,
                            new HttpEntity<>(requestDto),
                            responseType
                    );

            FastApiApiResponse<FastApiChatResponseDto> body = responseEntity.getBody();

            // 🌟 성공/실패 여부를 body.success()로 아주 우아하게 판별!
            if (body != null && body.success() && body.data() != null) {
                return body.data(); // 성공했으니 데이터만 쏙 빼서 리턴
            } else {
                // success가 false로 왔을 경우 (에러 처리)
                String errorMsg = body != null && body.error() != null
                        ? body.error().message()
                        : "원인을 알 수 없는 에러가 발생했습니다.";
                log.warn("FastAPI 내부 에러 응답: {}", errorMsg);
                return new FastApiChatResponseDto("AI 서버 안내: " + errorMsg, null);
            }

        } catch (Exception e) {
            // 네트워크 단절 등 아예 통신 자체가 터졌을 때
            log.error("AI 서버 통신 치명적 오류: ", e);
            return new FastApiChatResponseDto("현재 AI 서버에 연결할 수 없습니다.", null);
        }
    }
}
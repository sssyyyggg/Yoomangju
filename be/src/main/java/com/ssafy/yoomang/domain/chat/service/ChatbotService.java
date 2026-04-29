package com.ssafy.yoomang.domain.chat.service;

import com.ssafy.yoomang.domain.chat.dto.request.ChatbotRequestDto;
import com.ssafy.yoomang.domain.chat.dto.response.ChatbotResponseDto;
import com.ssafy.yoomang.domain.chat.entity.ChatSession;
import com.ssafy.yoomang.domain.chat.entity.mongo.ChatHistory;
import com.ssafy.yoomang.domain.chat.entity.mongo.ChatMessage;
import com.ssafy.yoomang.domain.chat.repository.ChatSessionRepository;
import com.ssafy.yoomang.domain.chat.repository.mongo.ChatHistoryRepository;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestTemplate;

import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

@Slf4j
@Service
@RequiredArgsConstructor
public class ChatbotService {

    private final ChatSessionRepository chatSessionRepository;
    private final ChatHistoryRepository chatHistoryRepository;
    private final UserRepository userRepository;

    @Transactional
    public ChatbotResponseDto routeAndRespond(ChatbotRequestDto request, Long userId) {
        String prompt = request.getUserPrompt();
        String sessionId = request.getSessionId();

        // 1. 세션 확인 및 생성 (MySQL)
        ChatSession chatSession = chatSessionRepository.findById(sessionId)
                .orElseGet(() -> createNewChatSession(sessionId, userId, prompt));

        // 2. 채팅 히스토리 확인 및 유저 메시지 추가 (MongoDB)
        ChatHistory chatHistory = chatHistoryRepository.findBySessionId(sessionId)
                .orElseGet(() -> ChatHistory.builder().sessionId(sessionId).build());
        chatHistory.addMessage(createMessage("user", prompt));

        // 3. AI 서버(FastAPI) 호출
        ChatbotResponseDto responseDto = callAiServer(sessionId, prompt);

        // 4. AI 응답 히스토리에 추가 및 저장
        chatHistory.addMessage(createMessage("assistant", responseDto.getAnswer()));
        chatHistoryRepository.save(chatHistory);

        // 5. 세션 요약 업데이트 및 저장 (MySQL)
        chatSession.updateSessionSummary(responseDto.getAnswer());
        chatSessionRepository.save(chatSession);

        return responseDto;
    }

    private ChatbotResponseDto callAiServer(String sessionId, String prompt) {
        try {
            RestTemplate restTemplate = new RestTemplate();
            // Docker 환경: yoomang-fastapi / 로컬 개발 환경: localhost
            String aiServerUrl = "http://yoomang-fastapi:8000/api/ai/route";

            Map<String, String> requestBody = new HashMap<>();
            requestBody.put("prompt", prompt);

            // FastAPI로부터 ai_answer를 포함한 응답을 받음
            Map<String, Object> aiResponse = restTemplate.postForObject(aiServerUrl, requestBody, Map.class);
            String aiAnswer = (aiResponse != null) ? (String) aiResponse.get("ai_answer") : "AI 서버 응답이 비어있습니다.";

            return ChatbotResponseDto.builder()
                    .sessionId(sessionId)
                    .answer(aiAnswer)
                    .build();

        } catch (Exception e) {
            log.error("AI 서버(FastAPI) 통신 중 오류 발생: ", e);
            return ChatbotResponseDto.builder()
                    .sessionId(sessionId)
                    .answer("죄송합니다. 현재 AI 서버와 통신할 수 없습니다.")
                    .build();
        }
    }

    private ChatSession createNewChatSession(String sessionId, Long userId, String firstMessage) {
        User user = userRepository.findById(userId).orElseThrow();
        return ChatSession.builder()
                .sessionId(sessionId)
                .user(user)
                .title(firstMessage.length() > 15 ? firstMessage.substring(0, 15) + "..." : firstMessage)
                .build();
    }

    private ChatMessage createMessage(String role, String content) {
        return ChatMessage.builder()
                .messageId(UUID.randomUUID().toString())
                .role(role)
                .content(content)
                .timestamp(LocalDateTime.now())
                .build();
    }
}
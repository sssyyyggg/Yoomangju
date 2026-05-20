package com.ssafy.yoomang.domain.chat.service;

// 🌟 [수정된 부분 1] 새롭게 분리한 Request / Response DTO 임포트

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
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
import com.ssafy.yoomang.domain.recipe.entity.MongoRecipe;
import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import com.ssafy.yoomang.domain.recipe.repository.MongoRecipeRepository;
import com.ssafy.yoomang.domain.recipe.repository.RecipeRepository;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
import com.ssafy.yoomang.global.exception.CustomException;
import com.ssafy.yoomang.global.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpMethod;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.RestTemplate;

import java.time.LocalDateTime;
import java.util.*;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class ChatbotService {

    private final ChatSessionRepository chatSessionRepository;
    private final ChatMessageRepository chatMessageRepository; // 초기 생성했던 ChatHistory 대체용 repository임
    private final UserRepository userRepository;
    private final RecipeRepository recipeRepository;
    private final MongoRecipeRepository mongoRecipeRepository;

    private final RestTemplate restTemplate = new RestTemplate();
    private final ObjectMapper objectMapper; // JSON 파싱을 위해 주입

    // 채팅방 목록 조회 (MySQL 전용)
    @Transactional(readOnly = true)
    public List<ChatSessionListResponseDto> getSessionList(Long userId) {

        // 파라미터로 받은 userId를 쿼리 메서드에 넘김
        List<ChatSession> sessions = chatSessionRepository.findByUserIdAndStatusOrderByUpdatedAtDesc(userId, "ACTIVE");

        return sessions.stream().map(session -> ChatSessionListResponseDto.builder()
                .sessionId(session.getSessionId())
                .title(session.getTitle())
                .lastMessagePreview(session.getLastMessagePreview())
                .updatedAt(session.getUpdatedAt())
                .build()
        ).collect(Collectors.toList());
    }

    @Transactional
    public void deleteSession(Long userId, String sessionId) {
        // 본인의 세션이면서 ACTIVE 상태인 것만 찾아서 삭제 처리
        ChatSession session = chatSessionRepository.findBySessionIdAndUserIdAndStatus(sessionId, userId, "ACTIVE")
                .orElseThrow(() -> new CustomException(ErrorCode.CHAT_SESSION_NOT_FOUND));

        session.delete(); // 상태를 DELETED로 변경
    }

    @Transactional
    public ChatSessionListResponseDto updateSessionTitle(Long userId, String sessionId, String newTitle) {
        // 본인의 세션이면서 ACTIVE 상태인 것만 조회 (삭제된 방은 수정 불가)
        ChatSession session = chatSessionRepository.findBySessionIdAndUserIdAndStatus(sessionId, userId, "ACTIVE")
                .orElseThrow(() -> new CustomException(ErrorCode.CHAT_SESSION_NOT_FOUND));

        session.updateTitle(newTitle);

        return ChatSessionListResponseDto.builder()
                .sessionId(session.getSessionId())
                .title(session.getTitle())
                .lastMessagePreview(session.getLastMessagePreview())
                .updatedAt(session.getUpdatedAt())
                .build();
    }

    // 무한 스크롤 커서 페이징 조회 (MongoDB 전용)
    @Transactional(readOnly = true)
    public List<ChatMessageResponseDto> getMessages(Long userId, String sessionId, String cursorId) {

        // 방이 존재하는지 확인
        ChatSession session = chatSessionRepository.findById(sessionId)
                .orElseThrow(() -> new CustomException(ErrorCode.CHAT_SESSION_NOT_FOUND));

        // 남의 방인지 소유권 검증
        if (!session.getUser().getId().equals(userId)) {
            throw new CustomException(ErrorCode.FORBIDDEN_ACCESS); // 403 권한 없음
        }

        // 메시지 조회
        List<ChatMessage> messages = (cursorId == null || cursorId.isEmpty())
                ? chatMessageRepository.findTop20BySessionIdOrderByIdDesc(sessionId) // 첫 진입 시 가장 최근 메세지 조회
                : chatMessageRepository.findTop20BySessionIdAndIdLessThanOrderByIdDesc(sessionId, cursorId); // 스크롤 시 커서 기준 이전 메세지 조회

        // 모든 메시지에 포함된 Mapping Key들을 중복 없이 수집
        List<String> allMappingKeys = messages.stream()
                .filter(msg -> msg.getRelatedRecipeIds() != null)
                .flatMap(msg -> msg.getRelatedRecipeIds().stream())
                .distinct()
                .collect(Collectors.toList());

        // MySQL에서 한 번에 조회하여 Map(Key: MappingKey, Value: PK)으로 변환
        Map<String, Long> recipeMap = recipeRepository.findAllByMappingKeyIn(allMappingKeys)
                .stream()
                .collect(Collectors.toMap(Recipe::getMappingKey, Recipe::getId));

        // 몽고DB에서 메타데이터 한번에 조회
        Map<String, MongoRecipe> mongoMap = mongoRecipeRepository.findByMappingKeyIn(allMappingKeys)
                .stream()
                .collect(Collectors.toMap(MongoRecipe::getMappingKey, r -> r));

        return messages.stream().map(msg -> {

            // 각 메시지마다 가지고 있는 Mapping Key를 PK로 변환
            List<Long> pkIds = new ArrayList<>();
            List<ChatMessageResponseDto.RecipeInfo> infos = new ArrayList<>();

            if (msg.getRelatedRecipeIds() != null) {
                for (String key : msg.getRelatedRecipeIds()) {
                    Long pk = recipeMap.get(key);
                    if (pk != null) {
                        pkIds.add(pk); // 1. PK 추가

                        // 2. 몽고DB에서 꺼낸 이름과 문헌 정보를 포함한 객체 추가
                        MongoRecipe mRecipe = mongoMap.get(key);
                        infos.add(ChatMessageResponseDto.RecipeInfo.builder()
                                .recipeId(pk)
                                .title(mRecipe != null ? mRecipe.getTitle() : "이름 없음")
                                .source(mRecipe != null ? mRecipe.getSource() : "문헌 없음")
                                .build());
                    }
                }
            }

            return ChatMessageResponseDto.builder()
                    .messageId(msg.getId())
                    .role(msg.getRole())
                    .content(msg.getContent())
                    .timestamp(msg.getTimestamp())
//                    .relatedRecipeIds(msg.getRelatedRecipeIds())  // 지워도 문제 없을 시, 아예 삭제 하기
                    .recipeIds(pkIds) // 매핑된 PK 리스트
                    .recipeInfos(infos)
                    .build();
        }).collect(Collectors.toList());
    }

    // 세션이 없으면 즉석에서 만들고, 바로 FastAPI로 전송
    @Transactional
    public ChatMessageResponseDto askChatbot(Long userId, ChatbotAskRequestDto request) {
        String sessionId = request.getSessionId();
        ChatSession chatSession;
        String userQuestion = request.getQuestion();

        // 세션 ID가 비어있으면 즉시 "새 채팅방" 생성 (Lazy Creation)
        if (sessionId == null || sessionId.trim().isEmpty()) {
            sessionId = UUID.randomUUID().toString(); // 즉시 만든 ID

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

        // 유저의 질문을 몽고DB에 저장 (위에서 생성한 sessionId 사용)
        ChatMessage userMessage = ChatMessage.builder()
                .sessionId(sessionId)
                .userId(userId)
                .role("user")
                .content(userQuestion)
                .timestamp(LocalDateTime.now())
                .build();
        chatMessageRepository.save(userMessage);

        // FastAPI 호출 (방금 생성한 sessionId가 즉시 넘어감)
        FastApiChatResponseDto aiResponse = callFastApi(sessionId, userQuestion, request.getLiquorType());
        List<String> referenceKeys = aiResponse.getReferenceRecipeIds();

        // 매핑 키를 PK(ID)로 변환하고, 몽고DB에서 상세 정보(이름, 문헌)를 가져와 조립하는 로직
        List<Long> recipePkIds = new ArrayList<>();
        List<ChatMessageResponseDto.RecipeInfo> recipeInfos = new ArrayList<>();

        if (referenceKeys != null && !referenceKeys.isEmpty()) {
            // 1. RDB 조회 (PK 확보)
            Map<String, Long> rdbMap = recipeRepository.findAllByMappingKeyIn(referenceKeys)
                    .stream()
                    .collect(Collectors.toMap(Recipe::getMappingKey, Recipe::getId));

            // 2. 몽고DB 조회 (술 이름, 문헌명 확보)
            Map<String, MongoRecipe> mongoMap = mongoRecipeRepository.findByMappingKeyIn(referenceKeys)
                    .stream()
                    .collect(Collectors.toMap(MongoRecipe::getMappingKey, r -> r));

            // 3. 두 데이터를 합쳐서 DTO 리스트 생성
            for (String key : referenceKeys) {
                Long pk = rdbMap.get(key);
                MongoRecipe mRecipe = mongoMap.get(key);

                if (pk != null) {
                    recipePkIds.add(pk); // 기존 배열용

                    // 화면 표출용 객체 생성
                    recipeInfos.add(ChatMessageResponseDto.RecipeInfo.builder()
                            .recipeId(pk)
                            .title(mRecipe != null ? mRecipe.getTitle() : "이름 없음")
                            .source(mRecipe != null ? mRecipe.getSource() : "문헌 없음")
                            .build());
                }
            }
        }

        // AI 답변 몽고DB 저장
        ChatMessage aiMessage = ChatMessage.builder()
                .sessionId(sessionId)
                .userId(userId)
                .role("assistant")
                .content(aiResponse.getAnswer())
                .timestamp(LocalDateTime.now())
                .relatedRecipeIds(referenceKeys) // 몽고DB에 원본 매핑키 저장
                .build();
        chatMessageRepository.save(aiMessage);

        // 채팅방(MySQL) 메시지 카운트 업데이트
        chatSession.updateSessionSummary(aiResponse.getAnswer());
        chatSessionRepository.save(chatSession);

        // 프론트엔드에게 새로 만들어진 sessionId와 조립된 응답 내용을 반환
        return ChatMessageResponseDto.builder()
                .sessionId(sessionId)
                .messageId(aiMessage.getId())
                .role(aiMessage.getRole())
                .content(aiMessage.getContent())
                .timestamp(aiMessage.getTimestamp())
                .relatedRecipeIds(aiMessage.getRelatedRecipeIds())
                .recipeIds(recipePkIds) // 기존 Long 리스트 (삭제해도 무방)
                .recipeInfos(recipeInfos)
                .build();
    }

    @Value("${ai.chatbot.url}")
    private String aiServerUrl;

    private FastApiChatResponseDto callFastApi(String sessionId, String question, String liquorType) {

        FastApiChatRequestDto requestDto = new FastApiChatRequestDto(sessionId, question, liquorType);

        var responseType = new ParameterizedTypeReference<FastApiApiResponse<FastApiChatResponseDto>>() {};

        int maxRetries = 3; // 최대 재시도 횟수

        for (int attempt = 1; attempt <= maxRetries; attempt++) {
            try {
                ResponseEntity<FastApiApiResponse<FastApiChatResponseDto>> responseEntity =
                        restTemplate.exchange(
                                aiServerUrl + "/api/v1/chat/v2",
                                HttpMethod.POST,
                                new HttpEntity<>(requestDto),
                                responseType
                        );

                FastApiApiResponse<FastApiChatResponseDto> body = responseEntity.getBody();

                if (body != null && body.success() && body.data() != null) {
                    return body.data(); // 성공하면 즉시 리턴하고 루프 탈출
                } else {
                    throw new CustomException(ErrorCode.AI_INTERNAL_ERROR);
                }

            } catch (HttpStatusCodeException e) {
                String errorBodyString = e.getResponseBodyAsString();
                try {
                    FastApiApiResponse<?> errorResponse = objectMapper.readValue(errorBodyString, FastApiApiResponse.class);

                    if (errorResponse != null && errorResponse.error() != null) {
                        var errorDetail = errorResponse.error();
                        String aiErrorCode = errorDetail.code();

                        log.error("[AI 에러 발생] 시도 횟수: {}/{}, 코드: {}, 메시지: {}",
                                attempt, maxRetries, aiErrorCode, errorDetail.message());

                        // 핵심 로직: retryable이 true이고, 아직 최대 시도 횟수가 남았다면 재시도
                        if (errorDetail.retryable() && attempt < maxRetries) {
                            log.info("1초 후 AI 서버에 요청을 재시도합니다.");
                            try {
                                Thread.sleep(1000); // 1초 대기 (백오프)
                            } catch (InterruptedException ie) {
                                Thread.currentThread().interrupt();
                            }
                            continue; // 다음 루프로 넘어가서 통신을 다시 시도함
                        }

                        // 재시도가 불가능(false)하거나, 최대 횟수를 다 썼다면 예외를 던짐
                        switch (aiErrorCode) {
                            case "SESSION_LOCKED": throw new CustomException(ErrorCode.AI_SESSION_LOCKED);
                            case "REDIS_UNAVAILABLE": throw new CustomException(ErrorCode.AI_REDIS_UNAVAILABLE);
                            case "MONGO_UNAVAILABLE": throw new CustomException(ErrorCode.AI_MONGO_UNAVAILABLE);
                            case "UPSTREAM_LLM_ERROR": throw new CustomException(ErrorCode.AI_UPSTREAM_LLM_ERROR);
                            case "INVALID_SESSION_PAYLOAD": throw new CustomException(ErrorCode.AI_INVALID_SESSION_PAYLOAD);
                            case "VALIDATION_ERROR": throw new CustomException(ErrorCode.AI_VALIDATION_ERROR);
                            default: throw new CustomException(ErrorCode.AI_INTERNAL_ERROR);
                        }
                    }
                } catch (JsonProcessingException parseException) {
                    log.error("에러 바디 JSON 파싱 실패: {}", errorBodyString);
                }

                // 파싱 실패 또는 알 수 없는 에러인데 횟수가 끝났다면
                if (attempt == maxRetries) {
                    throw new CustomException(ErrorCode.AI_INTERNAL_ERROR);
                }

            } catch (Exception e) {
                log.error("AI 서버 연결 실패 또는 타임아웃 (시도 {}/{}): ", attempt, maxRetries, e);
                // 네트워크 문제 등은 재시도해볼 가치가 있으므로 시도 횟수가 남았다면 대기 후 재시도
                if (attempt < maxRetries) {
                    try {
                        Thread.sleep(1500); // 네트워크 문제는 조금 더 길게(1.5초) 대기
                    } catch (InterruptedException ie) {
                        Thread.currentThread().interrupt();
                    }
                    continue;
                }
                throw new CustomException(ErrorCode.AI_SERVER_TIMEOUT);
            }
        }

        // 문법상 도달할 일은 없지만 컴파일 에러 방지용
        throw new CustomException(ErrorCode.AI_INTERNAL_ERROR);
    }
}
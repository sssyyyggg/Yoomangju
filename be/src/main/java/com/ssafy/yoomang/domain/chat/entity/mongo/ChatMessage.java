package com.ssafy.yoomang.domain.chat.entity.mongo;

import lombok.*;
import java.time.LocalDateTime;
import java.util.List;

/**
 * MongoDB의 ChatHistory 문서 내부에 배열(리스트)로 저장될 객체입니다.
 * (@Document 어노테이션이 필요 없는 순수 Java 객체입니다)
 */
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ChatMessage {

    private String messageId; // 개별 메시지 식별자 (UUID)

    private String role; // "user" 또는 "assistant"

    private String content; // 대화 내용

    private LocalDateTime timestamp; // 메시지 전송 시간

    private String generateStatus; // "RULE_BASED" 또는 "AI_GENERATED"

    private List<String> relatedRecipeIds; // 관련 레시피 ID들 (선택적)

    // AI 메타데이터 (몽고DB는 Object 타입으로 유연하게 저장 가능)
    private Object retrieval;
    private Object aiMetadata;
}
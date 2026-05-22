// 패키지: com.ssafy.yoomang.domain.chat.entity.mongo
package com.ssafy.yoomang.domain.chat.entity.mongo;

import lombok.*;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.index.Indexed;
import org.springframework.data.mongodb.core.mapping.Document;
import org.springframework.data.mongodb.core.mapping.Field;

import java.time.LocalDateTime;
import java.util.List;

@Document(collection = "chat_messages")
@Getter
@Setter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor
@Builder
public class ChatMessage {

    @Id
    private String id; // MongoDB ObjectId (커서 역할)

    @Indexed
    private String sessionId; // MySQL ChatSession의 외래키

    @Indexed
    private Long userId; // 유저별 통계 및 추적용

    private String role; // "user" 또는 "assistant"
    private String content; // 대화 내용
    private LocalDateTime timestamp;

    @Field("related_recipe_ids")
    private List<String> relatedRecipeIds; // FastAPI가 준 추천 레시피 ID

    // AI/RAG 메타데이터
    private RetrievalData retrieval;
    @Field("ai_metadata")
    private AiMetadata aiMetadata;

    @Getter @Setter @Builder @NoArgsConstructor @AllArgsConstructor
    public static class RetrievalData {
        private String query;
        private Integer topK;
        private List<Object> results;
    }

    @Getter @Setter @Builder @NoArgsConstructor @AllArgsConstructor
    public static class AiMetadata {
        private String model;
        private Integer latencyMs;
        private Integer promptTokens;
        private Integer completionTokens;
    }
}
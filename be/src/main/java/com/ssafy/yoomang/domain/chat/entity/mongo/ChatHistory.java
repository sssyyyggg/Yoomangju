package com.ssafy.yoomang.domain.chat.entity.mongo;

import lombok.*;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.index.Indexed;
import org.springframework.data.mongodb.core.mapping.Document;

import java.util.ArrayList;
import java.util.List;

@Document(collection = "chat_history")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ChatHistory {

    @Id
    private String id; // 몽고DB 내부 ObjectId

    @Indexed(unique = true)
    private String sessionId; // 🌟 RDB의 session_id와 연결되는 핵심 키!

    @Builder.Default
    private List<ChatMessage> messages = new ArrayList<>();

    public void addMessage(ChatMessage message) {
        this.messages.add(message);
    }
}
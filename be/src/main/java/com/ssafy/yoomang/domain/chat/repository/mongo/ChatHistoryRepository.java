package com.ssafy.yoomang.domain.chat.repository.mongo;

import com.ssafy.yoomang.domain.chat.entity.mongo.ChatHistory;
import org.springframework.data.mongodb.repository.MongoRepository;
import java.util.Optional;

public interface ChatHistoryRepository extends MongoRepository<ChatHistory, String> {
    Optional<ChatHistory> findBySessionId(String sessionId);
}
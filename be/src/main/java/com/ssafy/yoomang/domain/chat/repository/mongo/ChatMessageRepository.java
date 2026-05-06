// 패키지: com.ssafy.yoomang.domain.chat.repository.mongo
package com.ssafy.yoomang.domain.chat.repository.mongo;

import com.ssafy.yoomang.domain.chat.entity.mongo.ChatMessage;
import org.springframework.data.mongodb.repository.MongoRepository;
import java.util.List;

public interface ChatMessageRepository extends MongoRepository<ChatMessage, String> {

    // 커서가 없을 때 (첫 스크롤): 가장 최근 메시지 20개
    List<ChatMessage> findTop20BySessionIdOrderByIdDesc(String sessionId);

    // 커서가 있을 때 (무한 스크롤): 특정 ID(커서) 이전의 메시지 20개
    List<ChatMessage> findTop20BySessionIdAndIdLessThanOrderByIdDesc(String sessionId, String id);
}
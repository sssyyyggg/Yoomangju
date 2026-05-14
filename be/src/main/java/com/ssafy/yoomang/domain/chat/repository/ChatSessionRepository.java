package com.ssafy.yoomang.domain.chat.repository;

import com.ssafy.yoomang.domain.chat.entity.ChatSession;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface ChatSessionRepository extends JpaRepository<ChatSession, String> {

    // 유저 아이디로 채팅방을 찾고, 업데이트 시간 기준 내림차순(최신순) 정렬
    List<ChatSession> findByUserIdAndStatusOrderByUpdatedAtDesc(Long userId, String status);

    // 특정 사용자의 활성화된 세션인지 확인하며 조회
    Optional<ChatSession> findBySessionIdAndUserIdAndStatus(String sessionId, Long userId, String status);
}
package com.ssafy.yoomang.domain.chat.repository;

import com.ssafy.yoomang.domain.chat.entity.ChatSession;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface ChatSessionRepository extends JpaRepository<ChatSession, String> {

    // 유저 아이디로 채팅방을 찾고, 업데이트 시간 기준 내림차순(최신순) 정렬
    List<ChatSession> findByUserIdOrderByUpdatedAtDesc(Long userId);

}
package com.ssafy.yoomang.domain.chat.repository;

import com.ssafy.yoomang.domain.chat.entity.ChatSession;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ChatSessionRepository extends JpaRepository<ChatSession, String> {
}
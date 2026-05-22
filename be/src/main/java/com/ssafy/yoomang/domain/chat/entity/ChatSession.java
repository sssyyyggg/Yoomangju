package com.ssafy.yoomang.domain.chat.entity;

import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.global.entity.BaseTimeEntity;
import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "chat_session")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor
@Builder
public class ChatSession extends BaseTimeEntity {

    @Id
    @Column(name = "session_id", length = 255)
    private String sessionId; // UUID 또는 프론트에서 넘겨준 ID 사용

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id", nullable = false)
    private User user;

    @Column(length = 255)
    private String title;

    @Column(name = "last_message_preview", length = 5000)
    private String lastMessagePreview;

    @Column(name = "message_count")
    @Builder.Default
    private Integer messageCount = 0;

    @Column(length = 20)
    @Builder.Default
    private String status = "ACTIVE"; // ACTIVE, DELETED

    // 메시지가 도착했을 때 세션 정보를 업데이트하는 메서드
    public void updateSessionSummary(String lastMessagePreview) {
        this.lastMessagePreview = lastMessagePreview;
        // 메시지가 핑(User) 퐁(AI) 2개씩 생기므로 +2 (상황에 맞게 조절 가능)
        this.messageCount += 2;
    }

    public void delete() {
        this.status = "DELETED";
    }

    public void updateTitle(String newTitle) {
        if (newTitle != null && !newTitle.isBlank()) {
            this.title = newTitle;
        }
    }
}

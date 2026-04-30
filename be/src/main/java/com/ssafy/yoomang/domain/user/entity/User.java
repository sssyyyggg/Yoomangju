package com.ssafy.yoomang.domain.user.entity;

import com.ssafy.yoomang.global.entity.BaseTimeEntity;
import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "users")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor
@Builder
public class User extends BaseTimeEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "user_id")
    private Long id;

    @Column(nullable = false, unique = true, length = 100)
    private String email;

    @Column(nullable = false, length = 255)
    private String password;

    @Column(nullable = false, length = 50)
    private String nickname; // 🌟 다시 추가

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "level_id", nullable = false)
    private UserLevel userLevel;

    @Column(name = "current_exp")
    private Integer currentExp = 0;

    @Column(name = "log_id")
    private Long lastLogId;

    // --- 비즈니스 메서드 ---
    public void addExp(int exp) {
        this.currentExp += exp;
    }

    public void levelUp(UserLevel newLevel) {
        this.userLevel = newLevel;
    }

    public void updateNickname(String nickname) { // 닉네임 수정용
        this.nickname = nickname;
    }

    // User.java (엔티티 클래스 내부에 추가)
    public void updatePassword(String newPassword) {
        this.password = newPassword;
    }
}
package com.ssafy.yoomang.domain.user.entity;

import com.ssafy.yoomang.global.entity.BaseTimeEntity;
import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "users")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED) // 기본 생성자 접근 제어 (JPA 표준)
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
    private String nickname;

    // 레벨 테이블 연관관계 (N:1) - 반드시 지연 로딩(LAZY) 설정!
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "level_id", nullable = false)
    private UserLevel userLevel;

    @Column(name = "current_exp")
    private Integer currentExp = 0;

    // 역정규화 컬럼: 가장 최근 작성한 양조 일지 ID (조회 성능 최적화용)
    // 순환 참조(Circular Reference) 방지를 위해 객체(BrewingLog) 대신 Long ID 값만 들고 있게 합니다.
    @Column(name = "log_id")
    private Long lastLogId;

    // 경험치 획득 비즈니스 메서드
    public void addExp(int exp) {
        this.currentExp += exp;
    }

    // 레벨업 비즈니스 메서드
    public void levelUp(UserLevel newLevel) {
        this.userLevel = newLevel;
    }

    public void updateLastLogId(Long logId) {
        this.lastLogId = logId;
    }
}
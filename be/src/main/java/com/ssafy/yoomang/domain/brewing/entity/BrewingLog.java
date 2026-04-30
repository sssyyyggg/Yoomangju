package com.ssafy.yoomang.domain.brewing.entity;

import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import com.ssafy.yoomang.global.entity.BaseTimeEntity;
import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDate;

@Entity
@Table(name = "brewing_logs")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor
@Builder
public class BrewingLog extends BaseTimeEntity { // 생성/수정일 자동화 상속

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "log_id")
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id", nullable = false)
    private User user;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "recipe_id")
    private Recipe recipe;

    @Column(length = 255)
    private String title;

    @Column(name = "start_date")
    private LocalDate startDate;

    @Column(name = "expected_end_date")
    private LocalDate expectedEndDate;

    @Enumerated(EnumType.STRING)
    @Column(length = 20, name = "status", nullable = false)
    private BrewingStatus status; // 예: PROCEEDING, COMPLETED

    @Column(columnDefinition = "TEXT")
    private String memo;

    @Column(name = "literature_name")
    private String literatureName; // 🌟 추가: 문헌 이름 저장

    // 신규: 경험치 중복 지급 방지 플래그 (기본값 false)
    @Column(name = "is_exp_granted", nullable = false)
    @Builder.Default // @Builder 사용 시 기본값 설정을 위해 필요함
    private Boolean isExpGranted = false;

    // 🌟 수정: literatureName 파라미터 추가
    public void update(String title, LocalDate expectedEndDate, BrewingStatus status, String memo, String literatureName) {
        if (title != null) this.title = title;
        if (expectedEndDate != null) this.expectedEndDate = expectedEndDate;
        if (status != null) this.status = status;
        if (memo != null) this.memo = memo;
        if (literatureName != null) this.literatureName = literatureName; // 반영
    }

    // 신규: 양조 완료 비즈니스 메서드 (상태 변경 + 경험치 지급 여부 반환)
    public boolean completeBrewing() {
        this.status = BrewingStatus.COMPLETED;

        // 아직 경험치를 안 받았다면? -> 플래그를 true로 바꾸고 "경험치 줘!"(true) 반환
        if (!this.isExpGranted) {
            this.isExpGranted = true;
            return true;
        }

        // 이미 받았다면? -> "경험치 주지 마!"(false) 반환
        return false;
    }
}
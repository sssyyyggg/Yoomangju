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

    public void update(String title, LocalDate expectedEndDate, BrewingStatus status, String memo) {
        if (title != null) this.title = title;
        if (expectedEndDate != null) this.expectedEndDate = expectedEndDate;
        if (status != null) this.status = status;
        if (memo != null) this.memo = memo;
    }
}
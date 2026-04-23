package com.ssafy.yoomang.domain.recipe.entity;

import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "literature")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor
@Builder
public class Literature {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "literature_id")
    private Long id;

    private String title;
    private String author;

    @Column(name = "write_at")
    private Integer writeAt; // 작성 연도/시기

    @Column(columnDefinition = "TEXT")
    private String memo;
}
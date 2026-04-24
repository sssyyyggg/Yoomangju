package com.ssafy.yoomang.domain.recipe.entity;

import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDate;

@Entity
@Table(name = "tmi_content")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor
@Builder
public class TmiContent {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "tmi_id")
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "recipe_id")
    private Recipe recipe;

    @Column(length = 100)
    private String category;

    @Column(columnDefinition = "TEXT")
    private String content;

    @Column(name = "display_date")
    private LocalDate displayDate;
}

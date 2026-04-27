package com.ssafy.yoomang.domain.recipe.dto.response;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Getter
@NoArgsConstructor
@AllArgsConstructor
public class LiteratureResponseDto {
    private Long id;
    private String title;

    // 엔티티를 DTO로 변환하는 정적 팩토리 메서드
    public static LiteratureResponseDto from(com.ssafy.yoomang.domain.recipe.entity.Literature literature) {
        return new LiteratureResponseDto(literature.getId(), literature.getTitle());
    }
}
package com.ssafy.yoomang.domain.recipe.dto.response;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import java.util.List;

@Getter
@Builder
@AllArgsConstructor
public class RecipePageResponseDto {
    private List<RecipeResponseDto> data;
    private PageMeta meta;

    @Getter
    @AllArgsConstructor
    public static class PageMeta {
        private long totalElements;
        private int totalPages;
        private int currentPage;
        private int size;
    }
}
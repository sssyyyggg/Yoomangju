package com.ssafy.yoomang.domain.brewing.dto.request;

import com.ssafy.yoomang.domain.brewing.entity.BrewingStatus;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Getter;
import lombok.NoArgsConstructor;
import java.time.LocalDate;

@Getter
@NoArgsConstructor
public class BrewingLogRequest {
    @NotNull(message = "레시피 ID는 필수입니다.")
    private Long recipeId;

    private Long literatureId; // 추가: 레시피에 해당하는 문헌 아이디

    @NotBlank(message = "제목을 입력해주세요.")
    private String title;

    @NotNull(message = "시작일을 입력해주세요.")
    private LocalDate startDate;

    private LocalDate expectedEndDate;
    private BrewingStatus status; // 수정 시 사용
    private String memo;
}
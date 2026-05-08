package com.ssafy.yoomang.domain.simulation.controller;

import com.ssafy.yoomang.domain.simulation.dto.request.SimulationRequestDto;
import com.ssafy.yoomang.domain.simulation.dto.response.SimulationResponseDto;
import com.ssafy.yoomang.domain.simulation.service.SimulationService;
import com.ssafy.yoomang.global.util.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "발효 시뮬레이션 API", description = "전통주 발효 결과 예측 및 AI 피드백")
@RestController
@RequestMapping("/api/simulations")
@RequiredArgsConstructor
public class SimulationController {

    private final SimulationService simulationService;

    @PostMapping
    @Operation(summary = "발효 시뮬레이션 실행")
    public ApiResponse<SimulationResponseDto> runSimulation(@RequestBody SimulationRequestDto request) {
        // 이제 서비스가 String이 아닌 DTO 객체를 반환합니다.
        SimulationResponseDto response = simulationService.runSimulation(request);

        // 객체를 넘겨주면 ApiResponse가 자동으로 'data' 필드 안에 JSON 구조로 넣어줍니다.
        return ApiResponse.success(response);
    }
    // TODO: 향후 Service 단에서 recipeId로 원본 데이터를 조회하고 비교하는 로직 완성하기
}
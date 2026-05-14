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

        SimulationResponseDto response = simulationService.runSimulation(request);

        return ApiResponse.success(response);
    }
}
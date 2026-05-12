package com.ssafy.yoomang.domain.simulation.dto.response;

import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

@Getter
@Setter
@NoArgsConstructor
public class SimulationResponseDto {
    private String title;
    private String source;
    private String categoryGrain;

    private String simulationStatus;
    private String estimatedAbv;
    private TastePrediction tastePrediction;
    private String expertFeedback;

    private String ttsAudioBase64;

    @Getter
    @Setter
    @NoArgsConstructor
    public static class TastePrediction {
        private String sweetness;
        private String acidity;
    }
}
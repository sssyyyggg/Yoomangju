package com.ssafy.yoomang.domain.simulation.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.yoomang.domain.recipe.entity.MongoRecipe;
import com.ssafy.yoomang.domain.recipe.repository.MongoRecipeRepository;
import com.ssafy.yoomang.domain.simulation.dto.request.SimulationRequestDto;
import com.ssafy.yoomang.domain.simulation.dto.response.SimulationResponseDto;
import com.ssafy.yoomang.global.exception.CustomException;
import com.ssafy.yoomang.global.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class SimulationService {

    private final OpenAiService openAiService;
    private final MongoRecipeRepository mongoRecipeRepository;
    private final ObjectMapper objectMapper;

    public SimulationResponseDto runSimulation(SimulationRequestDto request) {

        MongoRecipe originalRecipe = mongoRecipeRepository.findByMappingKey(request.getRecipeId())
                .orElseThrow(() -> new CustomException(ErrorCode.RECIPE_NOT_FOUND));

        double userGrainAmount = 0.0;
        double userWaterAmount = 0.0;
        double userNurukAmount = 0.0;

        // LLM의 상세 분석을 위해 유저가 입력한 재료명과 양을 텍스트로 정리
        String userDetailIngredients = request.getIngredients().stream()
                .map(ing -> ing.getName() + ": " + ing.getAmount() + "g/ml")
                .collect(Collectors.joining(", "));

        for (SimulationRequestDto.IngredientDto ing : request.getIngredients()) {
            String name = ing.getName();
            Double amount = ing.getAmount();
            if (amount == null) continue;

            if (isWater(name)) userWaterAmount += amount;
            else if (isGrain(name)) userGrainAmount += amount;
            else if (isNuruk(name)) userNurukAmount += amount;
        }

        List<String> originalIngredients = originalRecipe.getIngredientNames();
        List<String> userIngredientNames = request.getIngredients().stream()
                .map(SimulationRequestDto.IngredientDto::getName)
                .toList();

        List<String> missingIngredients = new java.util.ArrayList<>();
        if (originalIngredients != null) {
            for (String orig : originalIngredients) {
                boolean isProvided = userIngredientNames.stream()
                        .anyMatch(userName -> userName.contains(orig) || orig.contains(userName));
                if (!isProvided) missingIngredients.add(orig);
            }
        }

        String status;
        String estimatedAbv;
        String missingText = missingIngredients.isEmpty() ? "없음" : String.join(", ", missingIngredients);

        if (!missingIngredients.isEmpty()) {
            status = "INGREDIENT_MISSING";
            estimatedAbv = "측정 불가";
        } else {
            status = determineStatusByOriginal(
                    userGrainAmount, userWaterAmount, userNurukAmount,
                    originalRecipe,
                    request.getTemperature(), request.getFermentationDays()
            );
            estimatedAbv = calculateEstimatedAbv(userGrainAmount, userWaterAmount);
        }

        // LLM에게 더블 체킹 권한 부여 (원본 제조법과 유저의 상세 재료 구성 전달)
        String prompt = String.format("""
        너는 전통주 명인이야. 유저가 '%s'를 빚으려고 해.
        
        [원본 레시피 제조 방법]
        %s
        
        [유저가 실제로 넣은 재료 구성]
        %s
        
        [백엔드 시스템 연산 결과]
        - 누락된 필수 재료: %s
        - 수분 및 물리적 상태: %s
        - 예상 도수: %s
        
        명인의 시각으로 다음을 수행해줘:
        1. 백엔드가 판별한 수분 상태를 기본으로 하되, 원본 제조법(멥쌀/찹쌀 비중 등)과 비교했을 때 유저의 재료 구성이 변칙적인지 더블 체킹해.
        2. 재료가 빠졌다면 따끔하게 충고하고, 재료 비율이 원본과 다를 때 생길 맛의 변화를 설명해줘.
        
        응답은 반드시 아래 JSON 형식으로만 작성해.
        {
          "estimatedAbv": "%s",
          "tastePrediction": {"sweetness": "단맛 정도", "acidity": "신맛 정도"},
          "expertFeedback": "상태값과 재료 구성을 종합한 명인의 피드백"
        }
        
        어려운 용어는 최대한 쉽게 알려줘. 프로그래밍 용어나 여기서 명시한 상태값 등은 직접 적지말고 자연스럽게 풀어서 설명해.
        """,
                originalRecipe.getTitle(),
                originalRecipe.getIndexText(),
                userDetailIngredients,
                missingText, status, estimatedAbv, estimatedAbv);

        String aiJsonResponse = openAiService.getSimulationFeedback(prompt);

        if (aiJsonResponse.startsWith("```")) {
            aiJsonResponse = aiJsonResponse.replaceAll("```json|```", "").trim();
        }

        try {
            SimulationResponseDto responseDto = objectMapper.readValue(aiJsonResponse, SimulationResponseDto.class);
            responseDto.setSimulationStatus(status);

            responseDto.setTitle(originalRecipe.getTitle());
            responseDto.setSource(originalRecipe.getSource());
            responseDto.setCategoryGrain(originalRecipe.getCategoryGrain());

            String feedbackText = responseDto.getExpertFeedback();
            if (feedbackText != null && !feedbackText.isEmpty()) {
                log.info("📢 전문가 피드백 TTS 변환 시작...");
                String base64Audio = openAiService.generateTts(feedbackText);
                responseDto.setTtsAudioBase64(base64Audio);
                log.info("✅ TTS 변환 완료");
            }

            return responseDto;
        } catch (Exception e) {
            log.error("AI 응답 파싱 실패: {}", aiJsonResponse, e);
            throw new CustomException(ErrorCode.INTERNAL_SERVER_ERROR);
        }
    }

    private String determineStatusByOriginal(double userGrain, double userWater, double userNuruk,
                                             MongoRecipe original, Integer temperature, Integer days) {

        if (userGrain == 0) return "GRAIN_SHORTAGE";

        if (temperature != null && (temperature > 30 || temperature < 15)) return "ENVIRONMENT_ERROR";
        if (days != null && days > 40) return "OVER_FERMENTED";

        double originalGrain = 0.0;
        double originalWater = 0.0;
        double originalNuruk = 0.0;

        if (original.getProcess() != null) {
            for (MongoRecipe.ProcessStep step : original.getProcess()) {
                if (step.getIngredients() != null) {
                    for (MongoRecipe.IngredientDetail detail : step.getIngredients()) {
                        String name = detail.getName();
                        Double amt = detail.getAmount();
                        if (amt == null) continue;

                        if (isWater(name)) originalWater += amt;
                        else if (isGrain(name)) originalGrain += amt;
                        else if (isNuruk(name)) originalNuruk += amt;
                    }
                }
            }
        }

        double userWaterRatio = userWater / userGrain;
        double userNurukRatio = userNuruk / userGrain;

        if (originalGrain > 0) {
            double originalWaterRatio = originalWater / originalGrain;
            double originalNurukRatio = originalNuruk / originalGrain;

            log.info("수치 검증 - 원본 물비율: {}, 유저 물비율: {}", originalWaterRatio, userWaterRatio);
            log.info("수치 검증 - 원본 누룩비율: {}, 유저 누룩비율: {}", originalNurukRatio, userNurukRatio);

            // 1. 수분량 대조
            if (userWaterRatio > originalWaterRatio * 1.5) return "WATER_EXCESS";
            if (userWaterRatio < originalWaterRatio * 0.7) return "WATER_SHORTAGE";

            // 2. 누룩량 대조 (고정값이 아닌 원본 비율 기반으로 정교화)
            if (userNurukRatio > originalNurukRatio * 2.0) return "NURUK_EXCESS";
            if (userNurukRatio < originalNurukRatio * 0.5) return "NURUK_SHORTAGE";
        }

        return "PERFECT_BALANCE";
    }

    private String calculateEstimatedAbv(double grainAmount, double waterAmount) {
        double totalVolume = grainAmount + waterAmount;
        if (totalVolume <= 0) return "측정 불가";
        double abv = (grainAmount * 0.15 / totalVolume) * 100;
        return String.format("%.1f%%", abv);
    }

    private boolean isWater(String name) { return name.matches(".*(물|정제수|냉수|찬물|정화수|쌀뜨물|장류수|약수).*"); }
    private boolean isGrain(String name) { return name.matches(".*(쌀|보리|밀|수수|조|기장|옥수수|율무|메밀|녹두|콩|팥|밤|고구마).*"); }
    private boolean isNuruk(String name) { return name.matches(".*(누룩|백효|진국|백국|효모|곡자|국자|이화곡).*"); }
}
package com.ssafy.yoomang.domain.simulation.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.yoomang.domain.recipe.entity.MongoRecipe;
import com.ssafy.yoomang.domain.recipe.repository.MongoRecipeRepository;
import com.ssafy.yoomang.domain.simulation.dto.request.SimulationRequestDto;
import com.ssafy.yoomang.domain.simulation.dto.response.SimulationResponseDto;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.List;

@Slf4j
@Service
@RequiredArgsConstructor
public class SimulationService {

    private final OpenAiService openAiService;
    private final MongoRecipeRepository mongoRecipeRepository;
    private final ObjectMapper objectMapper;

    public SimulationResponseDto runSimulation(SimulationRequestDto request) {

        // 1. 원본 DB 레시피 조회 (기준점)
        MongoRecipe originalRecipe = mongoRecipeRepository.findByMappingKey(request.getRecipeId())
                .orElseThrow(() -> new IllegalArgumentException("해당 레시피를 찾을 수 없습니다."));

        // 2. 원본 레시피의 허용 재료 목록
        List<String> originalIngredients = originalRecipe.getIngredientNames();

        double userGrainAmount = 0.0;
        double userWaterAmount = 0.0;
        double userNurukAmount = 0.0;

        // 🌟 1. 유저가 입력한 재료 이름만 따로 모아두기 (비교용)
        List<String> userIngredientNames = request.getIngredients().stream()
                .map(SimulationRequestDto.IngredientDto::getName)
                .toList();

        // 3. 유저 입력 데이터 분석
        for (SimulationRequestDto.IngredientDto ing : request.getIngredients()) {
            String name = ing.getName();
            Double amount = ing.getAmount();

            if (isWater(name)) userWaterAmount += amount;
            else if (isGrain(name)) userGrainAmount += amount;
            else if (isNuruk(name)) userNurukAmount += amount;
        }

        // 🌟 2. 원본에는 있는데 유저가 안 넣은 '누락된 재료' 찾기 (차집합)
        List<String> missingIngredients = new java.util.ArrayList<>();
        if (originalIngredients != null) {
            for (String orig : originalIngredients) {
                // 유저가 입력한 재료 중에 이 원본 재료(orig)가 포함되어 있는지 검사
                boolean isProvided = userIngredientNames.stream()
                        .anyMatch(userName -> userName.contains(orig) || orig.contains(userName));

                if (!isProvided) {
                    missingIngredients.add(orig); // 안 넣었으면 누락 리스트에 추가!
                }
            }
        }

        // 🌟 3. 상태 판별 분기 (재료가 누락되었으면 무조건 INGREDIENT_MISSING)
        String status;
        String estimatedAbv;
        String missingText = "없음";

        if (!missingIngredients.isEmpty()) {
            status = "INGREDIENT_MISSING"; // 새로운 상태값! 프론트엔드에서 "재료 부족" 이미지 띄우기 용도
            estimatedAbv = "측정 불가";
            missingText = String.join(", ", missingIngredients); // 예: "물, 누룩"
        } else {
            // 누락된 재료가 없을 때만 정상적인 비율 및 도수 계산 진행
            status = determineStatusByOriginal(
                    userGrainAmount, userWaterAmount, userNurukAmount,
                    originalRecipe,
                    request.getTemperature(), request.getFermentationDays()
            );
            estimatedAbv = calculateEstimatedAbv(userGrainAmount, userWaterAmount);
        }

        // 🌟 4. 프롬프트에 '누락된 재료' 정보 추가! LLM이 똑똑해지는 마법의 문장
        String prompt = String.format("""
            너는 전통주 양조 명인이야. 유저가 '%s'를 빚으려고 해.
            백엔드 시스템이 연산한 결과는 다음과 같아:
            - 누락된 필수 재료: %s
            - 현재 수분 상태: %s
            - 예상 도수: %s
            
            만약 '누락된 필수 재료'가 '없음'이 아니라면, 수분 상태나 도수보다 먼저 "어떤 재료가 빠졌으니 꼭 넣어야 한다"고 강하게 피드백해줘.
            응답은 반드시 아래 JSON 형식으로만 작성해야 해. 다른 말은 절대 덧붙이지 마.
            
            {
              "estimatedAbv": "%s",
              "tastePrediction": {
                "sweetness": "단맛 정도 (예: 높음)",
                "acidity": "신맛 정도 (예: 낮음)"
              },
              "expertFeedback": "상태값에 따른 명인의 3줄 피드백"
            }
            """, originalRecipe.getTitle(), missingText, status, estimatedAbv, estimatedAbv);

        String aiJsonResponse = openAiService.getSimulationFeedback(prompt);

        // 6. 응답 문자열 정제 (마크다운 코드 블록 제거)
        if (aiJsonResponse.startsWith("```")) {
            aiJsonResponse = aiJsonResponse.replaceAll("```json|```", "").trim();
        }

        try {
            // 7. 정제된 JSON을 DTO로 변환 후, 자바가 계산한 팩트(상태값) 주입
            SimulationResponseDto responseDto = objectMapper.readValue(aiJsonResponse, SimulationResponseDto.class);
            responseDto.setSimulationStatus(status);

            return responseDto;
        } catch (Exception e) {
            log.error("AI 응답 파싱 실패. 원본 응답: {}", aiJsonResponse, e);
            throw new RuntimeException("AI 응답 형식이 올바르지 않습니다.");
        }
    }

    // ==========================================
    // 🌟 대조 로직: 원본 레시피 "process" 기반 상태 판별
    // ==========================================
    private String determineStatusByOriginal(double userGrain, double userWater, double userNuruk,
                                             MongoRecipe original, Integer temperature, Integer days) {

        if (userGrain == 0) return "GRAIN_SHORTAGE";

        // 1. 온도/기간 판별
        if (temperature != null) {
            if (temperature > 30) return "OVER_FERMENTED";
            if (temperature < 15) return "UNDER_FERMENTED";
        }
        if (days != null && days > 40) return "OVER_FERMENTED";

        // 2. 원본 레시피(JSON)의 process에서 오리지널 물/곡물량 추출하여 비율 계산
        double originalGrain = 0.0;
        double originalWater = 0.0;

        if (original.getProcess() != null) {
            for (MongoRecipe.ProcessStep step : original.getProcess()) {
                if (step.getIngredients() != null) {
                    for (MongoRecipe.IngredientDetail detail : step.getIngredients()) {
                        String name = detail.getName();
                        Double amt = detail.getAmount();
                        if (amt == null) continue;

                        if (isWater(name)) originalWater += amt;
                        else if (isGrain(name)) originalGrain += amt;
                    }
                }
            }
        }

        // 3. 유저의 수분 비율과 오리지널 수분 비율 대조
        double userWaterRatio = userWater / userGrain;

        if (originalGrain > 0) {
            double originalRatio = originalWater / originalGrain;

            if (userWaterRatio > originalRatio * 1.5) return "WATER_EXCESS";
            if (userWaterRatio < originalRatio * 0.7) return "WATER_SHORTAGE";

        } else {
            // 원본 데이터 용량 추출 실패 시 보편 룰 적용
            if (userWaterRatio > 1.5) return "WATER_EXCESS";
            if (userWaterRatio < 0.8) return "WATER_SHORTAGE";
        }

        // 4. 누룩 비율 판별 (발효 과학 공통 적용)
        double userNurukRatio = userNuruk / userGrain;
        if (userNurukRatio > 0.20) return "NURUK_EXCESS";
        if (userNurukRatio < 0.05) return "NURUK_SHORTAGE";

        return "PERFECT_BALANCE";
    }

    private String calculateEstimatedAbv(double grainAmount, double waterAmount) {
        double totalVolume = grainAmount + waterAmount;
        if (totalVolume <= 0) return "측정 불가";
        double abv = (grainAmount * 0.15 / totalVolume) * 100;
        return String.format("%.1f%%", abv);
    }

    // 유저 입력 재료가 원본 레시피의 재료 목록에 존재하는지(유사한지) 확인하는 헬퍼
    private boolean isIngredientMatch(String inputName, List<String> originalNames) {
        for (String origName : originalNames) {
            if (origName.contains(inputName) || inputName.contains(origName)) {
                return true;
            }
        }
        return false;
    }

    private boolean isWater(String name) {
        return name.matches(".*(물|정제수|냉수|찬물|정화수|쌀뜨물|장류수|약수).*");
    }

    private boolean isGrain(String name) {
        return name.matches(".*(쌀|보리|밀|수수|조|기장|옥수수|율무|메밀|녹두|콩|팥|밤|고구마).*");
    }

    private boolean isNuruk(String name) {
        return name.matches(".*(누룩|백효|진국|백국|효모|곡자|국자|이화곡).*");
    }
}
package com.ssafy.yoomang.domain.chat.service;

import com.ssafy.yoomang.domain.chat.dto.request.ChatbotRequestDto;
import com.ssafy.yoomang.domain.chat.dto.response.ChatbotResponseDto;
import com.ssafy.yoomang.domain.chat.entity.ChatSession;
import com.ssafy.yoomang.domain.chat.entity.mongo.ChatHistory;
import com.ssafy.yoomang.domain.chat.entity.mongo.ChatMessage;
import com.ssafy.yoomang.domain.chat.repository.ChatSessionRepository;
import com.ssafy.yoomang.domain.chat.repository.mongo.ChatHistoryRepository;
import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import com.ssafy.yoomang.domain.recipe.entity.RecipeIngredient;
import com.ssafy.yoomang.domain.recipe.repository.RecipeIngredientRepository;
import com.ssafy.yoomang.domain.recipe.repository.RecipeRepository;
import com.ssafy.yoomang.domain.recipe.repository.SourceRepository;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestTemplate;

import java.time.LocalDateTime;
import java.util.*;
import java.util.regex.Matcher;

@Slf4j
@Service
@RequiredArgsConstructor
public class ChatbotRouterService {

    private final ChatSessionRepository chatSessionRepository;
    private final ChatHistoryRepository chatHistoryRepository;
    private final UserRepository userRepository;
    private final RecipeRepository recipeRepository;
    private final RecipeIngredientRepository recipeIngredientRepository;
    private final SourceRepository sourceRepository;

    @Transactional
    public ChatbotResponseDto routeAndRespond(ChatbotRequestDto request, Long userId) {
        String prompt = request.getUserPrompt();
        String sessionId = request.getSessionId();

        ChatSession chatSession = chatSessionRepository.findById(sessionId)
                .orElseGet(() -> createNewChatSession(sessionId, userId, prompt));

        ChatHistory chatHistory = chatHistoryRepository.findBySessionId(sessionId)
                .orElseGet(() -> ChatHistory.builder().sessionId(sessionId).build());
        chatHistory.addMessage(createMessage("user", prompt, null));

        RuleIntent intent = RuleIntent.classify(prompt);
        ChatbotResponseDto responseDto;
        String generateStatus = "RULE_BASED";

        switch (intent) {
            case RATIO_CALC:
                responseDto = handleRatioCalculation(sessionId, prompt);
                break;
            case INGREDIENT_INQUIRY:
                responseDto = handleIngredientInquiry(sessionId, prompt);
                break;
            case UNKNOWN:
            default:
                responseDto = callAiSemanticRouter(sessionId, prompt);
                generateStatus = "AI_GENERATED";
                break;
        }

        chatHistory.addMessage(createMessage("assistant", responseDto.getAnswer(), generateStatus));
        chatHistoryRepository.save(chatHistory);

        chatSession.updateSessionSummary(responseDto.getAnswer());
        chatSessionRepository.save(chatSession);

        return responseDto;
    }

    // 🌟 AI 서버 통신 (Docker 환경 맞춤 URL)
    private ChatbotResponseDto callAiSemanticRouter(String sessionId, String prompt) {
        try {
            RestTemplate restTemplate = new RestTemplate();

            // 🚨 주의: Docker Compose로 실행 중이면 yoomang-fastapi,
            // 인텔리제이(로컬)에서 따로 실행 중이면 localhost를 써야 합니다!
            // 일단 Docker 환경에 맞춰 설정했습니다. (로컬 테스트 시 localhost로 변경)
            String aiServerUrl = "http://yoomang-fastapi:8000/api/ai/route";

            Map<String, String> requestBody = new HashMap<>();
            requestBody.put("prompt", prompt);

            Map<String, Object> aiResponse = restTemplate.postForObject(aiServerUrl, requestBody, Map.class);

            String aiAnswer = (String) aiResponse.get("ai_answer");
            String intent = (String) aiResponse.get("intent");

            log.info("AI Router Result: Intent={}, Score={}", intent, aiResponse.get("confidence"));

            return ChatbotResponseDto.builder()
                    .sessionId(sessionId)
                    .answer(aiAnswer)
                    .build();

        } catch (Exception e) {
            log.error("AI 서버 통신 실패: ", e);
            return ChatbotResponseDto.builder()
                    .sessionId(sessionId)
                    .answer("죄송합니다. 현재 복잡한 질문을 처리하는 AI 서버가 응답하지 않고 있습니다. 잠시 후 다시 시도해 주세요.")
                    .build();
        }
    }

    // --------------------------------------------------------
    // 아래는 모두 복구된 룰베이스 로직들입니다! (절대 지우지 마세요)
    // --------------------------------------------------------

    private ChatbotResponseDto handleRatioCalculation(String sessionId, String prompt) {
        Matcher matcher = RuleIntent.RATIO_CALC.getPattern().matcher(prompt);
        if (!matcher.matches()) return buildSimpleResponse(sessionId, "수량 정보를 파악할 수 없습니다.");

        String ingredientName = matcher.group(1);
        double inputAmount = Double.parseDouble(matcher.group(2));
        String unit = matcher.group(3);

        String recipeName = findRecipeNameFromPrompt(prompt);
        if (recipeName == null) {
            return buildSimpleResponse(sessionId, String.format("'%s %.1f%s' 기준으로 계산해 드릴 수 있습니다. 어떤 전통주를 만드실 건가요?", ingredientName, inputAmount, unit));
        }

        List<Recipe> recipes = recipeRepository.findByTitleContaining(recipeName);
        if (recipes.isEmpty()) return buildSimpleResponse(sessionId, "해당 레시피 정보를 찾을 수 없습니다.");
        if (recipes.size() > 1) return handleMultipleRecipes(sessionId, recipeName, recipes);

        Recipe recipe = recipes.get(0);
        List<RecipeIngredient> ingredients = recipeIngredientRepository.findByRecipeWithIngredient(recipe);

        double multiplier = 0;
        boolean foundBase = false;

        for (RecipeIngredient ri : ingredients) {
            if (ri.getIngredient().getName().contains(ingredientName)) {
                multiplier = inputAmount / (double) ri.getAmount();
                foundBase = true;
                break;
            }
        }

        if (!foundBase) return buildSimpleResponse(sessionId, String.format("[%s]에는 %s 재료가 없습니다.", recipe.getTitle(), ingredientName));

        String litTitle = getLiteratureTitle(recipe);
        StringBuilder sb = new StringBuilder();
        sb.append(String.format("🍶 [%s] (%s) 비율 계산 결과 (%.2f배)\n", recipe.getTitle(), litTitle, multiplier));
        sb.append("----------------------------\n");
        for (RecipeIngredient ri : ingredients) {
            sb.append(String.format("- %s: %.1f%s\n", ri.getIngredient().getName(), ri.getAmount() * multiplier, ri.getUnit()));
        }

        return buildSimpleResponse(sessionId, sb.toString());
    }

    private ChatbotResponseDto handleIngredientInquiry(String sessionId, String prompt) {
        String recipeName = findRecipeNameFromPrompt(prompt);
        if (recipeName == null) return buildSimpleResponse(sessionId, "어떤 술의 재료가 궁금하신가요?");

        List<Recipe> recipes = recipeRepository.findByTitleContaining(recipeName);
        if (recipes.isEmpty()) return buildSimpleResponse(sessionId, "정보를 찾을 수 없습니다.");
        if (recipes.size() > 1) return handleMultipleRecipes(sessionId, recipeName, recipes);

        Recipe recipe = recipes.get(0);
        List<RecipeIngredient> ingredients = recipeIngredientRepository.findByRecipeWithIngredient(recipe);
        String litTitle = getLiteratureTitle(recipe);

        StringBuilder sb = new StringBuilder(String.format("🍶 [%s] (%s)의 주 재료입니다:\n", recipe.getTitle(), litTitle));
        ingredients.forEach(ri -> sb.append("- ").append(ri.getIngredient().getName()).append("\n"));

        return buildSimpleResponse(sessionId, sb.toString());
    }

    private ChatbotResponseDto handleMultipleRecipes(String sessionId, String recipeName, List<Recipe> recipes) {
        List<ChatbotResponseDto.RecipeOption> options = recipes.stream()
                .map(r -> ChatbotResponseDto.RecipeOption.builder()
                        .recipeId(r.getId())
                        .title(r.getTitle())
                        .literature(getLiteratureTitle(r))
                        .build())
                .toList();

        return ChatbotResponseDto.builder()
                .sessionId(sessionId)
                .answer(String.format("'%s'와(과) 관련된 레시피가 %d개 있습니다. 원하시는 문헌의 레시피를 선택해 주세요.", recipeName, recipes.size()))
                .recipeOptions(options)
                .build();
    }

    private String getLiteratureTitle(Recipe recipe) {
        return sourceRepository.findByRecipeWithLiterature(recipe)
                .map(source -> source.getLiterature().getTitle())
                .orElse("문헌 미상");
    }

    private ChatbotResponseDto buildSimpleResponse(String sessionId, String answer) {
        return ChatbotResponseDto.builder().sessionId(sessionId).answer(answer).build();
    }

    private String findRecipeNameFromPrompt(String prompt) {
        return recipeRepository.findAll().stream()
                .map(Recipe::getTitle)
                .filter(prompt::contains)
                .findFirst()
                .orElse(null);
    }

    private ChatSession createNewChatSession(String sessionId, Long userId, String firstMessage) {
        User user = userRepository.findById(userId).orElseThrow();
        return ChatSession.builder()
                .sessionId(sessionId).user(user)
                .title(firstMessage.length() > 15 ? firstMessage.substring(0, 15) + "..." : firstMessage)
                .build();
    }

    private ChatMessage createMessage(String role, String content, String status) {
        return ChatMessage.builder()
                .messageId(UUID.randomUUID().toString())
                .role(role).content(content).generateStatus(status)
                .timestamp(LocalDateTime.now()).build();
    }
}
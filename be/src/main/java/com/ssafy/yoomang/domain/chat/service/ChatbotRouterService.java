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

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;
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
    private final SourceRepository sourceRepository; // 🌟 추가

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

        switch (intent) {
            case RATIO_CALC:
                responseDto = handleRatioCalculation(sessionId, prompt);
                break;
            case INGREDIENT_INQUIRY:
                responseDto = handleIngredientInquiry(sessionId, prompt);
                break;
            default:
                responseDto = ChatbotResponseDto.builder()
                        .sessionId(sessionId)
                        .answer("AI 서버가 아직 준비되지 않았습니다.")
                        .build();
                break;
        }

        chatHistory.addMessage(createMessage("assistant", responseDto.getAnswer(), "RULE_BASED"));
        chatHistoryRepository.save(chatHistory);

        chatSession.updateSessionSummary(responseDto.getAnswer());
        chatSessionRepository.save(chatSession);

        return responseDto;
    }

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
        if (recipes.size() > 1) return handleMultipleRecipes(sessionId, recipeName, recipes); // 재료 비율 테스트 하려면 이 줄 주석 처리하기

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
                        .literature(getLiteratureTitle(r)) // 🌟 문헌 제목 가져오기
                        .build())
                .toList();

        return ChatbotResponseDto.builder()
                .sessionId(sessionId)
                .answer(String.format("'%s'와(과) 관련된 레시피가 %d개 있습니다. 원하시는 문헌의 레시피를 선택해 주세요.", recipeName, recipes.size()))
                .recipeOptions(options)
                .build();
    }

    // 🌟 Recipe ID로 Source와 Literature 제목을 가져오는 핵심 헬퍼
    private String getLiteratureTitle(Recipe recipe) {
        return sourceRepository.findByRecipeWithLiterature(recipe)
                .map(source -> source.getLiterature().getTitle()) // Literature 엔티티의 title 필드 사용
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
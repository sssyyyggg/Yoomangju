package com.ssafy.yoomang.domain.simulation.service;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Slf4j
@Service
@RequiredArgsConstructor
public class OpenAiService {

    private final RestTemplate restTemplate = new RestTemplate();

    @Value("${ai.openai.api-key}")
    private String apiKey;

    @Value("${ai.openai.base-url}")
    private String baseUrl;

    @Value("${ai.openai.chat-model}")
    private String chatModel;

    public String getSimulationFeedback(String prompt) {
        // 엔드포인트 조합 (보통 GMS URL 뒤에 /v1/chat/completions 가 붙습니다)
        String apiUrl = baseUrl + "/chat/completions";

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.setBearerAuth(apiKey);

        // OpenAI Chat Completions API 스펙에 맞춘 요청 바디 구성
        Map<String, Object> requestBody = new HashMap<>();
        requestBody.put("model", chatModel);
        requestBody.put("temperature", 0.3); // 너무 창의적이지 않게 조절

        // 🌟 핵심: LLM에게 무조건 JSON으로만 대답하라고 강제하는 옵션
        requestBody.put("response_format", Map.of("type", "json_object"));

        Map<String, String> message = new HashMap<>();
        message.put("role", "user");
        message.put("content", prompt);
        requestBody.put("messages", List.of(message));

        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(requestBody, headers);

        try {
            ResponseEntity<Map> response = restTemplate.postForEntity(apiUrl, entity, Map.class);

            // 응답 파싱: choices[0].message.content 추출
            List<Map<String, Object>> choices = (List<Map<String, Object>>) response.getBody().get("choices");
            Map<String, Object> responseMessage = (Map<String, Object>) choices.get(0).get("message");

            return (String) responseMessage.get("content"); // 이 값이 바로 우리가 원하는 JSON 문자열입니다.

        } catch (Exception e) {
            log.error("OpenAI API 호출 에러: ", e);
            throw new RuntimeException("AI 시뮬레이션 결과를 가져오지 못했습니다.");
        }
    }
}
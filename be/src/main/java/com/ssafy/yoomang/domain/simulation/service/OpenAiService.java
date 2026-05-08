package com.ssafy.yoomang.domain.simulation.service;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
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
        // GMS URL은 이미 전체 경로를 포함하고 있으므로 그대로 사용합니다.
        String apiUrl = baseUrl;

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        // 클로드 전용 필수 헤더 설정
        headers.set("x-api-key", apiKey);
        headers.set("anthropic-version", "2023-06-01");

        // Anthropic Messages API 스펙에 맞춘 요청 바디 구성
        Map<String, Object> requestBody = new HashMap<>();
        requestBody.put("model", chatModel);

        // 클로드 모델은 max_tokens를 필수로 요구합니다.
        requestBody.put("max_tokens", 1024);
        requestBody.put("temperature", 0.3);

        Map<String, String> message = new HashMap<>();
        message.put("role", "user");
        message.put("content", prompt);

        requestBody.put("messages", List.of(message));

        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(requestBody, headers);

        try {
            // API 호출
            ResponseEntity<Map> response = restTemplate.postForEntity(apiUrl, entity, Map.class);
            Map<String, Object> body = response.getBody();

            // 클로드 응답 파싱: content[0].text 추출
            if (body != null && body.containsKey("content")) {
                List<Map<String, Object>> contents = (List<Map<String, Object>>) body.get("content");
                if (!contents.isEmpty()) {
                    return (String) contents.get(0).get("text");
                }
            }

            log.error("응답 데이터 구조가 예상과 다릅니다: {}", body);
            throw new RuntimeException("AI 응답 데이터 파싱에 실패했습니다.");

        } catch (Exception e) {
            log.error("AI 시뮬레이션 호출 에러: ", e);
            throw new RuntimeException("AI 시뮬레이션 결과를 가져오지 못했습니다.");
        }
    }
}
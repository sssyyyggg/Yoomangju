package com.ssafy.yoomang.domain.simulation.service;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.Base64;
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

    public String generateTts(String text) {
        // GMS 전용 TTS 엔드포인트
        String ttsUrl = "https://gms.ssafy.io/gmsapi/api.openai.com/v1/audio/speech";

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.setBearerAuth(apiKey); // OpenAI 계열은 Bearer 인증 사용

        Map<String, Object> requestBody = new HashMap<>();
        requestBody.put("model", "gpt-4o-mini-tts");
        requestBody.put("input", text);
        requestBody.put("voice", "onyx"); // 여성 목소리(nova) 혹은 남성(onyx) 등 선택 가능
        requestBody.put("response_format", "mp3");

        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(requestBody, headers);

        try {
            // 음성 데이터(Binary)를 받아오기 위해 byte[] 타입으로 요청
            ResponseEntity<byte[]> response = restTemplate.postForEntity(ttsUrl, entity, byte[].class);

            if (response.getStatusCode() == HttpStatus.OK && response.getBody() != null) {
                // 바이트 배열을 Base64 문자열로 인코딩
                return Base64.getEncoder().encodeToString(response.getBody());
            }
            return null;
        } catch (Exception e) {
            log.error("TTS 생성 중 오류 발생: ", e);
            return null; // TTS 실패 시 응답은 나가되 음성만 안 나오도록 처리
        }
    }
}
package com.ssafy.yoomang.global.exception;

import lombok.AllArgsConstructor;
import lombok.Getter;

@Getter
@AllArgsConstructor
public enum ErrorCode {

    // 400 BAD_REQUEST : 잘못된 요청
    INVALID_INPUT_VALUE(400, "입력값이 올바르지 않습니다."),
    DUPLICATE_EMAIL(400, "이미 존재하는 이메일입니다."),

    // 401 UNAUTHORIZED : 인증되지 않은 사용자
    INVALID_PASSWORD(401, "비밀번호가 일치하지 않습니다."),
    UNAUTHORIZED(401, "로그인이 필요한 서비스입니다."),
    INVALID_AUTH_CODE(401, "인증코드가 일치하지 않습니다."),

    // 403 Forbidden : 인가 실패 / 접근 거부
    FORBIDDEN_ACCESS(403, "권한이 없습니다."),

    // 404 NOT_FOUND : 대상을 찾을 수 없음
    USER_NOT_FOUND(404, "존재하지 않는 이메일입니다."),
    RECIPE_NOT_FOUND(404, "해당 레시피를 찾을 수 없습니다."),
    LOG_NOT_FOUND(404, "양조 일지를 찾을 수 없습니다."),
    LITERATURE_NOT_FOUND(404,"없는 문헌입니다."),
    CHAT_SESSION_NOT_FOUND(404, "존재하지 않는 채팅방입니다."),

    // 500 INTERNAL_SERVER_ERROR : 서버 내부 에러
    INTERNAL_SERVER_ERROR(500, "서버 내부 오류가 발생했습니다."),
    EMAIL_SEND_FAILED(500,"이메일 발송 중 오류가 발생했습니다."),

    // 409 CONFLICT : 상태 충돌
    AI_SESSION_LOCKED(409, "현재 세션에서 다른 요청을 처리 중입니다. 잠시 후 다시 시도해주세요."),

    // 422 UNPROCESSABLE ENTITY : 데이터 형식 오류
    AI_VALIDATION_ERROR(422, "AI 서버로 전달된 데이터 형식이 올바르지 않습니다."),

    // 503 SERVICE UNAVAILABLE : 외부 서비스 일시적 장애 (재시도 가능)
    AI_REDIS_UNAVAILABLE(503, "AI 서버의 세션(Redis) 연결에 문제가 발생했습니다. 잠시 후 다시 시도해 주세요."),
    AI_MONGO_UNAVAILABLE(503, "AI 서버의 데이터(MongoDB) 연결에 문제가 발생했습니다. 잠시 후 다시 시도해 주세요."),
    AI_UPSTREAM_LLM_ERROR(503, "AI 모델(LLM) 호출 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."),

    // 500 INTERNAL_SERVER_ERROR : 서버 내부 에러
    AI_INTERNAL_ERROR(500, "AI 서버 내부에서 예상치 못한 오류가 발생했습니다."),
    AI_INVALID_SESSION_PAYLOAD(500, "AI 세션 데이터가 손상되었습니다."),
    // 504 GATEWAY TIMEOUT
    AI_SERVER_TIMEOUT(504, "AI 서버 응답 시간이 초과되었습니다.");

    private final int status;
    private final String message;
}
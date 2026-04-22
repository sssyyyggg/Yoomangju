package com.ssafy.yoomang.global.exception;

import com.ssafy.yoomang.global.util.ApiResponse;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@Slf4j // 로그(log)를 찍기 위한 어노테이션
@RestControllerAdvice // 👈 프로젝트 내의 모든 컨트롤러를 감시하는 CCTV 역할!
public class GlobalExceptionHandler {

    // 1. 우리가 직접 던진 에러(CustomException)를 낚아채는 곳
    @ExceptionHandler(CustomException.class)
    protected ResponseEntity<ApiResponse<?>> handleCustomException(CustomException e) {
        // 백엔드 터미널에 에러 이유를 빨간 글씨로 남김
        log.error("CustomException 터짐 : {}", e.getErrorCode().getMessage());

        ErrorCode errorCode = e.getErrorCode();

        // ApiResponse.error 상자에 담아서 프론트엔드로 전송
        return ResponseEntity
                .status(errorCode.getStatus())
                .body(ApiResponse.error(errorCode.getStatus(), errorCode.getMessage()));
    }

    // 2. 우리가 예상치 못한 자바 기본 에러(NullPointer 등)를 낚아채는 최후의 보루
    @ExceptionHandler(Exception.class)
    protected ResponseEntity<ApiResponse<?>> handleGeneralException(Exception e) {
        log.error("Unhandled Exception 터짐 : {}", e.getMessage(), e);

        return ResponseEntity
                .status(500) // 500은 서버 내부 에러를 뜻함
                .body(ApiResponse.error(500, "서버 내부에서 예상치 못한 오류가 발생했습니다."));
    }
}
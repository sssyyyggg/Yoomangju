package com.ssafy.yoomang.global.exception;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public class CustomException extends RuntimeException {
    // 우리가 만든 에러 사전을 가지고 있는 예외 클래스
    private final ErrorCode errorCode;
}
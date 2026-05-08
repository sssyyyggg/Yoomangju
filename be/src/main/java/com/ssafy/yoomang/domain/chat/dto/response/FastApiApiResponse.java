package com.ssafy.yoomang.domain.chat.dto.response;

// FastApiApiResponse.java
public record FastApiApiResponse<T>(
        boolean success,
        T data,
        ErrorDetail error
) {
    public record ErrorDetail(String code, String message, boolean retryable) {}
}
package com.ssafy.yoomang.global.util;

import lombok.AllArgsConstructor;
import lombok.Getter;

@Getter
@AllArgsConstructor
public class ApiResponse<T> {

    private final int status;     // HTTP 상태 코드 (예: 200, 400, 404)
    private final String message; // 결과 메시지 (예: "SUCCESS" 또는 에러 설명)
    private final T data;         // 프론트엔드가 진짜 필요로 하는 실제 데이터

    // 🟢 1. 데이터가 있는 성공 응답을 만들 때 사용
    public static <T> ApiResponse<T> success(T data) {
        return new ApiResponse<>(200, "SUCCESS", data);
    }

    // 🟢 2. 데이터가 없는 성공 응답을 만들 때 사용 (예: 삭제 완료, 로그아웃 완료)
    public static <T> ApiResponse<T> success(String message) {
        return new ApiResponse<>(200, message, null);
    }

    // 🔴 3. 에러가 발생했을 때 응답을 만들 때 사용
    public static <T> ApiResponse<T> error(int status, String message) {
        return new ApiResponse<>(status, message, null);
    }
}
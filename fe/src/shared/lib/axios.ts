import axios, { AxiosError } from "axios";

import { API_BASE_URL } from "@/shared/constants/api";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";
import { queryClient } from "@/shared/lib/queryClient";
import { ApiError, type ApiErrorResponse } from "@/shared/types/commonApiType";

const AUTH_PATHS = new Set(["/login", "/join"]);

/**
 * 세션 만료 alert 중복 방지
 */
let isSessionExpiredHandling = false;

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 10000,
});

function getRequestPath(url = ""): string {
  try {
    return new URL(url, API_BASE_URL).pathname;
  } catch {
    return url;
  }
}

function isAuthPath(url = ""): boolean {
  return AUTH_PATHS.has(getRequestPath(url));
}

function getSafeErrorMessage(error: AxiosError<ApiErrorResponse>): string {
  if (!error.response) {
    if (error.code === "ECONNABORTED") {
      return "요청 시간이 초과되었습니다. 잠시 후 다시 시도해주세요.";
    }

    return "네트워크 연결을 확인해주세요.";
  }

  return error.response.data?.message ?? "API 요청에 실패했습니다.";
}

/**
 * 세션 만료 공통 처리
 * - alert
 * - 인증 관련 캐시 제거
 * - 로그인 페이지 이동
 */
function handleSessionExpired() {
  if (isSessionExpiredHandling) {
    return;
  }

  isSessionExpiredHandling = true;

  queryClient.removeQueries({
    queryKey: QUERY_KEYS.AUTH.ALL,
  });

  if (typeof window !== "undefined") {
    const publicPaths = ["/", "/login", "/signup"];

    if (!publicPaths.includes(window.location.pathname)) {
      window.alert("세션이 만료되었습니다. 다시 로그인해주세요.");
      window.location.replace("/login");
    }
  }

  setTimeout(() => {
    isSessionExpiredHandling = false;
  }, 0);
}

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorResponse>) => {
    const status = error.response?.status;
    const message = getSafeErrorMessage(error);
    const errorCode = error.response?.data?.errorCode;
    const requestUrl = error.config?.url ?? "";

    /**
     * 네트워크 오류 / 타임아웃
     */
    if (!error.response) {
      return Promise.reject(new ApiError(message, 0, errorCode));
    }

    /**
     * 로그인 / 회원가입 요청의 401은 세션 만료 처리하지 않음
     */
    if (status === 401 && isAuthPath(requestUrl)) {
      return Promise.reject(new ApiError(message, 401, errorCode));
    }

    /**
     * 일반 API 요청에서 401 발생 시
     * 재발급 없이 세션 만료 처리 후 로그인 페이지로 이동
     */
    if (status === 401) {
      handleSessionExpired();

      return Promise.reject(
        new ApiError("세션이 만료되었습니다. 다시 로그인해주세요.", 401, errorCode)
      );
    }

    /**
     * 그 외 에러는 서버 message 그대로 전달
     */
    return Promise.reject(new ApiError(message, status ?? 500, errorCode));
  }
);

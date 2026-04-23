import axios, { AxiosError, type InternalAxiosRequestConfig } from "axios";

import { API_BASE_URL } from "@/shared/constants/api";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";
import { queryClient } from "@/shared/lib/queryClient";
import { ApiError, type ApiErrorResponse } from "@/shared/types/commonApiType";

interface CustomAxiosRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

const REISSUE_PATH = "/user/reissue";
const NON_RETRY_AUTH_PATHS = new Set(["/user/login", "/user/join", REISSUE_PATH]);

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 10000,
});

/**
 * reissue 전용 클라이언트
 * - 메인 api interceptor 순환 참조 방지
 * - authApi import 제거
 */
const reissueClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 10000,
});

/**
 * 동시에 여러 요청이 401일 때
 * reissue 요청을 한 번만 보내기 위한 공유 Promise
 */
let refreshPromise: Promise<void> | null = null;

/**
 * 세션 만료 alert 중복 방지
 */
let isSessionExpiredHandling = false;

function getRequestPath(url = ""): string {
  try {
    return new URL(url, API_BASE_URL).pathname;
  } catch {
    return url;
  }
}

function shouldSkipRefresh(url = ""): boolean {
  const path = getRequestPath(url);
  return NON_RETRY_AUTH_PATHS.has(path);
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
 * refresh token 기반 access token 재발급 요청
 * 성공 시 서버가 쿠키를 갱신하고 브라우저가 자동 저장함
 */
async function requestTokenRefresh(): Promise<void> {
  await reissueClient.post(REISSUE_PATH);
}

/**
 * 세션 만료 공통 처리
 * - alert
 * - 인증 관련 캐시 제거
 * - 로그인 페이지 이동
 */
function handleSessionExpired(message: string) {
  if (isSessionExpiredHandling) {
    return;
  }

  isSessionExpiredHandling = true;

  queryClient.removeQueries({
    queryKey: QUERY_KEYS.AUTH.ALL,
  });

  if (typeof window !== "undefined") {
    const publicPaths = ["/", "/login", "/signup"];
    // 사용자가 방금 로그아웃해서 '/'로 갔거나 로그인 페이지에 있는 경우 등
    // (Public Path에 머물고 있을 때는 알람과 리다이렉트를 억제)
    if (!publicPaths.includes(window.location.pathname)) {
      window.alert(message);
      window.location.replace("/login");
    }
  }

  setTimeout(() => {
    isSessionExpiredHandling = false;
  }, 0);
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<ApiErrorResponse>) => {
    const originalRequest = error.config as CustomAxiosRequestConfig | undefined;
    const status = error.response?.status;
    const message = getSafeErrorMessage(error);
    const errorCode = error.response?.data?.errorCode;
    const requestUrl = originalRequest?.url ?? "";
    const requestPath = getRequestPath(requestUrl);
    const isReissueRequest = requestPath === REISSUE_PATH;

    /**
     * config 자체가 없으면 재시도 불가
     */
    if (!originalRequest) {
      return Promise.reject(new ApiError(message, status ?? 500, errorCode));
    }

    /**
     * 네트워크 오류 / 타임아웃
     */
    if (!error.response) {
      return Promise.reject(new ApiError(message, 0, errorCode));
    }

    /**
     * 로그인 / 회원가입 / reissue는 refresh 재시도 대상에서 제외
     */
    if (status === 401 && shouldSkipRefresh(requestUrl)) {
      if (isReissueRequest) {
        handleSessionExpired("세션이 만료되었습니다. 다시 로그인해주세요.");
      }

      return Promise.reject(new ApiError(message, 401, errorCode));
    }

    /**
     * 일반 요청이 401이고 아직 재시도 전이면
     * 토큰 재발급 후 원래 요청 재실행
     */
    if (status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        if (!refreshPromise) {
          refreshPromise = requestTokenRefresh().finally(() => {
            refreshPromise = null;
          });
        }

        await refreshPromise;
        return api(originalRequest);
      } catch (refreshError) {
        /**
         * refresh token이 없거나 만료되었거나 유효하지 않은 경우
         * 백엔드가 401/403/404/400 중 무엇을 주더라도
         * 여기서 세션 만료로 통일 처리
         */
        const refreshAxiosError = refreshError as AxiosError<ApiErrorResponse>;
        const refreshMessage =
          refreshAxiosError.response?.data?.message ??
          "세션이 만료되었습니다. 다시 로그인해주세요.";

        handleSessionExpired(refreshMessage);

        return Promise.reject(
          new ApiError(
            refreshMessage,
            refreshAxiosError.response?.status ?? 401,
            refreshAxiosError.response?.data?.errorCode
          )
        );
      }
    }

    /**
     * 그 외 에러는 서버 message 그대로 전달
     */
    return Promise.reject(new ApiError(message, status ?? 500, errorCode));
  }
);

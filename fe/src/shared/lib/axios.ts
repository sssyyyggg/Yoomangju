import axios, { AxiosError } from "axios";

import { useAiChatStore } from "@/features/ai-chat/store/useAiChatStore";
import { API_BASE_URL } from "@/shared/constants/api";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";
import { isPublicPath } from "@/shared/constants/routes";
import { queryClient } from "@/shared/lib/queryClient";
import { ApiError, type ApiErrorResponse } from "@/shared/types/commonApiType";

const AUTH_API_PATHS = new Set([
  "/api/auth/login",
  "/api/auth/signup",
  "/api/auth/password/reset-request",
  "/api/auth/password/reset",
]);
const SESSION_EXPIRED_STATUSES = new Set([401, 403]);
const DEFAULT_ERROR_MESSAGE = "서버 요청에 문제가 생겼습니다. 관리자에게 문의하세요.";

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

function isAuthApiPath(url = ""): boolean {
  return AUTH_API_PATHS.has(getRequestPath(url));
}

function getSafeErrorMessage(error: AxiosError<ApiErrorResponse>): string {
  const message = error.response?.data?.message;

  if (typeof message === "string" && message.trim()) {
    return message;
  }

  return DEFAULT_ERROR_MESSAGE;
}

function handleSessionExpired(message: string) {
  if (isSessionExpiredHandling) {
    return;
  }

  isSessionExpiredHandling = true;

  queryClient.removeQueries({
    queryKey: QUERY_KEYS.AUTH.ALL,
  });
  queryClient.removeQueries({
    queryKey: QUERY_KEYS.chatbot.ALL(),
  });
  useAiChatStore.getState().reset();

  if (typeof window !== "undefined" && !isPublicPath(window.location.pathname)) {
    window.alert(message);
    window.location.replace("/login");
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

    if (!error.response) {
      return Promise.reject(new ApiError(message, 0, errorCode));
    }

    if (status && SESSION_EXPIRED_STATUSES.has(status) && isAuthApiPath(requestUrl)) {
      return Promise.reject(new ApiError(message, status, errorCode));
    }

    if (status && SESSION_EXPIRED_STATUSES.has(status)) {
      handleSessionExpired(message);

      return Promise.reject(new ApiError(message, status, errorCode));
    }

    return Promise.reject(new ApiError(message, status ?? 500, errorCode));
  }
);

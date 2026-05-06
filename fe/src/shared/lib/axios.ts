import axios, { AxiosError } from "axios";

import { API_BASE_URL } from "@/shared/constants/api";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";
import { queryClient } from "@/shared/lib/queryClient";
import { ApiError, type ApiErrorResponse } from "@/shared/types/commonApiType";

const AUTH_PATHS = new Set(["/login", "/join"]);
const SESSION_EXPIRED_STATUSES = new Set([401, 403]);
const AUTH_PATHS = new Set(["/login", "/signup"]);
const SESSION_EXPIRED_STATUSES = new Set([401, 403]);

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

    return "네트워크 오류가 발생했습니다.";
  }

  return error.response.data?.message ?? "API 요청 중 오류가 발생했습니다.";
}

function handleSessionExpired() {
function handleSessionExpired(message: string) {
  if (isSessionExpiredHandling) {
    return;
  }

  isSessionExpiredHandling = true;

  queryClient.removeQueries({
    queryKey: QUERY_KEYS.AUTH.ALL,
  });

  if (typeof window !== "undefined") {
    const publicPaths = ["/", "/login", "/signup", "/find-password"];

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
  (error: AxiosError<ApiErrorResponse>) => {
    const status = error.response?.status;
    const message = getSafeErrorMessage(error);
    const errorCode = error.response?.data?.errorCode;
    const requestUrl = error.config?.url ?? "";

    if (!error.response) {
      return Promise.reject(new ApiError(message, 0, errorCode));
    }

    if (status && SESSION_EXPIRED_STATUSES.has(status) && isAuthPath(requestUrl)) {
      return Promise.reject(new ApiError(message, status, errorCode));
    }

    if (status && SESSION_EXPIRED_STATUSES.has(status)) {
      handleSessionExpired(message);

      return Promise.reject(
        new ApiError("로그인 세션이 만료되었습니다. 다시 로그인해주세요.", status, errorCode)
      );
      // return Promise.reject(new ApiError(message, status, errorCode));
    }

    return Promise.reject(new ApiError(message, status ?? 500, errorCode));
  }
);

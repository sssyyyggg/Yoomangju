// api 통신 및 외부 서비스
import { api } from "@/shared/lib/axios";

import type {
  LoginRequest,
  LoginResponse,
  LogoutResponse,
  PasswordResetConfirmRequest,
  PasswordResetConfirmResponse,
  PasswordResetRequest,
  PasswordResetRequestResponse,
  SignupRequest,
  SignupResponse,
  UpdateMyInfoRequest,
  UpdateMyInfoResponse,
  UserInfoResponse,
} from "./types";

export const authApi = {
  login: async (data: LoginRequest) => {
    const response = await api.post<LoginResponse>("/api/auth/login", data);
    return response.data;
  },

  signup: async (data: SignupRequest) => {
    const response = await api.post<SignupResponse>("/api/auth/signup", data);
    return response.data.data;
  },

  getMyInfo: async () => {
    const response = await api.get<UserInfoResponse>("/api/users/me");
    return response.data.data;
  },

  updateMyInfo: async (data: UpdateMyInfoRequest) => {
    const response = await api.patch<UpdateMyInfoResponse>("/api/users/me", data);
    return response.data.data;
  },

  requestPasswordReset: async (data: PasswordResetRequest) => {
    const response = await api.post<PasswordResetRequestResponse>(
      "/api/auth/password/reset-request",
      data
    );
    return response.data;
  },

  resetPassword: async (data: PasswordResetConfirmRequest) => {
    const response = await api.post<PasswordResetConfirmResponse>("/api/auth/password/reset", data);
    return response.data;
  },

  logout: async () => {
    const response = await api.post<LogoutResponse>("/api/auth/logout");
    return response.data;
  },
};

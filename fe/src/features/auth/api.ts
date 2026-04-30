// api 통신 및 외부 서비스
import { api } from "@/shared/lib/axios";

import type {
  LoginRequest,
  LoginResponse,
  LogoutResponse,
  SignupRequest,
  SignupResponse,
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

  logout: async () => {
    const response = await api.post<LogoutResponse>("/api/auth/logout");
    return response.data;
  },
};

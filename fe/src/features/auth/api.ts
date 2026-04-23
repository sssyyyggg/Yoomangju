// api 통신 및 외부 서비스
import { api } from "@/shared/lib/axios";

import type {
  LoginRequest,
  LoginResponse,
  LogoutResponse,
  ReissueResponse,
  SignupRequest,
  SignupResponse,
  UserInfoResponse,
} from "./types";

export const authApi = {
  login: async (data: LoginRequest) => {
    const response = await api.post<LoginResponse>("/user/login", data);
    return response.data;
  },

  signup: async (data: SignupRequest) => {
    const response = await api.post<SignupResponse>("/user/join", data);
    return response.data.data;
  },

  getMyInfo: async () => {
    const response = await api.get<UserInfoResponse>("/user/me");
    return response.data.data;
  },

  reissueToken: async () => {
    const response = await api.post<ReissueResponse>("/user/reissue");
    return response.data;
  },

  logout: async () => {
    const response = await api.post<LogoutResponse>("/user/logout");
    return response.data;
  },
};

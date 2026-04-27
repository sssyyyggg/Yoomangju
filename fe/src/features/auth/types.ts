import type { ApiMessageResponse, ApiResponse } from "@/shared/types/commonApiType";

export interface AuthUser {
  id: number;
  email: string;
  name: string;
}
export interface LoginRequest {
  email: string;
  password: string;
}
export interface SignupRequest {
  email: string;
  password: string;
  nickname: string;
}

export type SignupResponse = ApiResponse<AuthUser>;

export type LoginResponse = ApiMessageResponse;

export type LogoutResponse = ApiMessageResponse;

export type UserInfoResponse = ApiResponse<AuthUser>;

export type ReissueResponse = ApiMessageResponse;

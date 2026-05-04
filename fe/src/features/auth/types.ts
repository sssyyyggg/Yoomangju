import type { ApiMessageResponse, ApiResponse } from "@/shared/types/commonApiType";

export interface AuthUser {
  userId: number;
  email: string;
  nickname: string;
}
export interface TokenUser {
  accessToken: string;
  userId: number;
  nickname: string;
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
export interface UpdateMyInfoRequest {
  nickname: string;
}
export interface PasswordResetRequest {
  email: string;
}
export interface PasswordResetConfirmRequest {
  email: string;
  auth_code: string;
  new_password: string;
}
export interface UserInfo {
  userId: number;
  email: string;
  nickname: string;
  levelName: string;
  currentExp: number;
  lastLogId: number;
}

export type SignupResponse = ApiResponse<AuthUser>;

export type LoginResponse = ApiResponse<TokenUser>;

export type LogoutResponse = ApiMessageResponse;

export type UserInfoResponse = ApiResponse<UserInfo>;

export type UpdateMyInfoResponse = ApiResponse<UserInfo>;

export type PasswordResetRequestResponse = ApiMessageResponse;

export type PasswordResetConfirmResponse = ApiMessageResponse;

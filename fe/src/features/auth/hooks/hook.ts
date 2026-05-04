import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { QUERY_KEYS } from "@/shared/constants/queryKeys";

import { authApi } from "../api";
import type {
  LoginRequest,
  PasswordResetConfirmRequest,
  PasswordResetRequest,
  SignupRequest,
  UpdateMyInfoRequest,
} from "../types";

interface UseAuthUserOptions {
  enabled?: boolean;
}

export const useAuthUser = ({ enabled = true }: UseAuthUserOptions = {}) => {
  return useQuery({
    queryKey: QUERY_KEYS.AUTH.USER(),
    queryFn: authApi.getMyInfo,
    enabled,
    retry: false,
    staleTime: 1000 * 60 * 5,
  });
};

export const useLogin = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: LoginRequest) => authApi.login(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.AUTH.USER(),
      });
    },
  });
};

export const useSignup = () => {
  return useMutation({
    mutationFn: (payload: SignupRequest) => authApi.signup(payload),
    retry: 0,
    throwOnError: false,
  });
};

export const useUpdateMyInfo = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: UpdateMyInfoRequest) => authApi.updateMyInfo(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.AUTH.USER(),
      });
    },
  });
};

export const usePasswordResetRequest = () => {
  return useMutation({
    mutationFn: (payload: PasswordResetRequest) => authApi.requestPasswordReset(payload),
    retry: 0,
    throwOnError: false,
  });
};

export const usePasswordReset = () => {
  return useMutation({
    mutationFn: (payload: PasswordResetConfirmRequest) => authApi.resetPassword(payload),
    retry: 0,
    throwOnError: false,
  });
};

export const useLogout = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: authApi.logout,
    onSuccess: () => {
      queryClient.setQueryData(QUERY_KEYS.AUTH.USER(), null);
      queryClient.removeQueries({
        queryKey: QUERY_KEYS.AUTH.ALL,
      });

      if (typeof window !== "undefined" && window.location.pathname !== "/") {
        window.location.replace("/");
      }
    },
    retry: 0,
  });
};

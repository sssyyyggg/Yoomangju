// 커스텀 React Hook - 공통 로직, 상태관리, 이벤트 처리
import { QUERY_KEYS } from '@/shared/constants/queryKeys';

import { authApi } from '../api';
import type { LoginRequest, SignupRequest } from '../types';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

export const useAuthUser = () => {
  return useQuery({
    queryKey: QUERY_KEYS.AUTH.USER(),
    queryFn: authApi.getMyInfo,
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

export const useLogout = () => {
  return useMutation({
    mutationFn: authApi.logout,
    onSuccess: () => {
      // 쿼리 클라이언트를 비우거나 invalidate하면 현재 마운트된 컴포넌트(MyPage 등)가
      // 즉시 재요청(/user/me)을 보내면서 401 알림이 발생하므로 하드 리다이렉션을 먼저 수행.
      if (typeof window !== 'undefined' && window.location.pathname !== '/') {
        window.location.replace('/');
      }
    },
    retry: 0,
  });
};

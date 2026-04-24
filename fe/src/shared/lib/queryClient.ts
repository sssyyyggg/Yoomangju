import { QueryClient } from "@tanstack/react-query";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // 1분 동안은 fresh로 간주
      staleTime: 1000 * 60,

      // 사용되지 않는 캐시는 5분 뒤 정리
      gcTime: 1000 * 60 * 5,

      // 실패 시 1번만 재시도
      retry: 1,

      // 개발 중 불필요한 재호출 방지
      refetchOnWindowFocus: false,

      // 네트워크가 다시 연결되면 stale query는 재호출 허용
      refetchOnReconnect: true,
    },
    mutations: {
      // 생성/수정/삭제는 자동 재시도 끔
      retry: 0,
    },
  },
});

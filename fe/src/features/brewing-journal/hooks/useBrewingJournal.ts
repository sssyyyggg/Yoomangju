import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { brewingJournalApi } from "../api";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";
import type { BrewingLogRegistRequest, BrewingLogUpdateRequest, BrewingMemoRegistRequest, BrewingMemoUpdateRequest } from "../types";

/**
 * 양조 일지 목록 조회 훅
 */
export const useBrewingLogList = () => {
  return useQuery({
    queryKey: QUERY_KEYS.brewingJournal.LISTS(),
    queryFn: () => brewingJournalApi.getLogList(),
  });
};

/**
 * 양조 일지 상세 조회 훅
 */
export const useBrewingLogDetail = (logId: number) => {
  return useQuery({
    queryKey: QUERY_KEYS.brewingJournal.detail(logId),
    queryFn: () => brewingJournalApi.getLogDetail(logId),
    enabled: !!logId,
  });
};

/**
 * 양조 일지 수정 훅
 */
export const useUpdateBrewingLog = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ logId, data }: { logId: number; data: BrewingLogUpdateRequest }) =>
      brewingJournalApi.updateLog(logId, data),
    onSuccess: (_, variables) => {
      // 수정 성공 시 해당 상세 및 전체 목록 무효화
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.brewingJournal.detail(variables.logId),
      });
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.brewingJournal.ALL(),
      });
    },
  });
};

/**
 * 양조 일지 등록 훅
 */
export const useRegisterBrewingLog = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: BrewingLogRegistRequest) => brewingJournalApi.registerLog(data),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.brewingJournal.ALL(),
      });
    },
  });
};

/**
 * 양조 일지 삭제 훅
 */
export const useDeleteBrewingLog = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (logId: number) => brewingJournalApi.deleteLog(logId),
    onSuccess: () => {
      // 삭제 성공 시 전체 목록 및 관련 쿼리 무효화
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.brewingJournal.ALL(),
      });
    },
  });
};

/**
 * 메모 작성 훅
 */
export const useCreateMemo = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ logId, data }: { logId: number; data: BrewingMemoRegistRequest }) =>
      brewingJournalApi.createMemo(logId, data),
    onSuccess: (_, variables) => {
      // 메모 작성 성공 시 해당 일지 상세 및 목록 무효화
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.brewingJournal.detail(variables.logId),
      });
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.brewingJournal.ALL(),
      });
    },
  });
};

/**
 * 메모 삭제 훅
 */
export const useDeleteMemo = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ logId, memoId }: { logId: number; memoId: number }) =>
      brewingJournalApi.deleteMemo(logId, memoId),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.brewingJournal.detail(variables.logId),
      });
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.brewingJournal.ALL(),
      });
    },
  });
};

/**
 * 메모 수정 훅
 */
export const useUpdateMemo = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ logId, memoId, data }: { logId: number; memoId: number; data: BrewingMemoUpdateRequest }) =>
      brewingJournalApi.updateMemo(logId, memoId, data),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.brewingJournal.detail(variables.logId),
      });
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.brewingJournal.ALL(),
      });
    },
  });
};

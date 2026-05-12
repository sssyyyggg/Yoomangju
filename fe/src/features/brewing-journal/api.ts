import { api } from "@/shared/lib/axios";
import type { 
  BrewingLogRegistRequest, 
  BrewingLogRegistResponse, 
  BrewingLogDetailResponse,
  BrewingLogListResponse,
  BrewingLogUpdateRequest,
  BrewingApiResponse,
  BrewingMemoRegistRequest,
  BrewingMemoUpdateRequest,
  BrewingMemoResponse
} from "./types";

export const brewingJournalApi = {
  /**
   * 양조 일지 생성
   * POST /api/log/regist
   */
  registerLog: async (data: BrewingLogRegistRequest) => {
    const response = await api.post<BrewingLogRegistResponse>(
      "/api/log/regist",
      data
    );
    return response.data;
  },

  /**
   * 양조 일지 상세 조회
   * GET /api/log/{logId}
   */
  getLogDetail: async (logId: number) => {
    const response = await api.get<BrewingLogDetailResponse>(
      `/api/log/${logId}`
    );
    return response.data;
  },

  /**
   * 양조 일지 목록 조회
   * GET /api/log/list
   */
  getLogList: async () => {
    const response = await api.get<BrewingLogListResponse>("/api/log/list");
    return response.data;
  },

  /**
   * 양조 일지 수정
   * PATCH /api/log/{logId}
   */
  updateLog: async (logId: number, data: BrewingLogUpdateRequest) => {
    const response = await api.patch<BrewingLogDetailResponse>(
      `/api/log/${logId}`,
      data
    );
    return response.data;
  },

  /**
   * 양조 일지 삭제
   * DELETE /api/log/{logId}
   */
  deleteLog: async (logId: number) => {
    const response = await api.delete<BrewingApiResponse<void>>(`/api/log/${logId}`);
    return response.data;
  },

  /**
   * 메모 작성
   * POST /api/log/{logId}/memos
   */
  createMemo: async (logId: number, data: BrewingMemoRegistRequest) => {
    const response = await api.post<BrewingMemoResponse>(
      `/api/log/${logId}/memos`,
      data
    );
    return response.data;
  },

  /**
   * 메모 삭제
   * DELETE /api/log/{logId}/memos/{memoId}
   */
  deleteMemo: async (logId: number, memoId: number) => {
    const response = await api.delete<BrewingApiResponse<void>>(
      `/api/log/${logId}/memos/${memoId}`
    );
    return response.data;
  },

  /**
   * 메모 수정
   * PATCH /api/log/{logId}/memos/{memoId}
   */
  updateMemo: async (logId: number, memoId: number, data: BrewingMemoUpdateRequest) => {
    const response = await api.patch<BrewingMemoResponse>(
      `/api/log/${logId}/memos/${memoId}`,
      data
    );
    return response.data;
  },
};

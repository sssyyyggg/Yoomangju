// ────────────────────────────────────────────────────────────────
// 양조 일지 타입 정의
// 추후 백엔드 API 연동 시 이 타입들을 기반으로 확장합니다.
// ────────────────────────────────────────────────────────────────

export type BrewingStatus =
  | 'preparing'   // 준비 중
  | 'fermenting'  // 발효 중
  | 'aging'       // 숙성 중
  | 'completed'   // 완성
  | 'failed';     // 실패


export type BrewingLogEntry = {
  id: string;
  date: string;        // ISO 날짜 문자열
  title: string;
  content: string;
  author?: string;
};

export type BrewingStage = {
  id: string;
  label: string;
  current: boolean;
  completed: boolean;
};

export type BrewingRecord = {
  id: string;
  name: string;           // 술 이름
  status: BrewingStatus;
  recipeId?: number;       // 선택된 레시피 ID
  recipe: string;          // 레시피 이름
  recipeSource?: string;   // 레시피 출처
  literatureId?: number;   // 문헌 ID
  literatureName?: string; // 문헌 이름
  startDate: string;       // YYYY-MM-DD
  expectedEndDate: string; // YYYY-MM-DD
  memo?: string;
  progress: number;
  volume: string;
  stages: BrewingStage[];
  logs: BrewingLogEntry[];
  createdAt: string;
  mappingKey?: string;
};

// ────────────────────────────────────────────────────────────────
// 양조 일지 생성 폼 타입 (모달에서 사용)
// ────────────────────────────────────────────────────────────────
export type BrewingFormData = {
  name: string;
  recipeId?: number;
  recipe: string;
  recipeSource: string;
  literatureId?: number;
  literatureName?: string;
  startDate: string;
  expectedEndDate: string;
  status: BrewingStatus;
  volume: string;
};

// ────────────────────────────────────────────────────────────────
// 백엔드 API 연동 타입 (Swagger 기반)
// ────────────────────────────────────────────────────────────────

/** 양조 일지 등록 요청 (POST /api/log/regist) */
export interface BrewingLogRegistRequest {
  recipeId: number;
  literatureId?: number;
  title: string;
  startDate: string;         // YYYY-MM-DD
  expectedEndDate: string;   // YYYY-MM-DD
  status: string;            // 예: "IN_PROGRESS"
}

/** 양조 일지 수정 요청 (PATCH /api/log/{logId}) */
export interface BrewingLogUpdateRequest {
  recipeId: number;
  literatureId?: number;
  title: string;
  startDate: string;
  expectedEndDate: string;
  status: string;
}

/** 메모 DTO */
export interface BrewingMemoDTO {
  memoId: number;
  title: string;
  content: string;
  createdAt: string;
}

/** 메모 작성 요청 (POST /api/log/{logId}/memos) */
export interface BrewingMemoRegistRequest {
  title: string;
  content: string;
}

/** 메모 수정 요청 (PATCH /api/log/{logId}/memos/{memoId}) */
export interface BrewingMemoUpdateRequest {
  title: string;
  content: string;
}

/** 메모 응답 (작성/수정 공통) */
export type BrewingMemoResponse = BrewingApiResponse<BrewingMemoDTO>;


/** 양조 일지 등록 응답 (200 OK) */
export interface BrewingLogRegistResponse {
  logId: number;
  recipeId: number;
  recipeTitle: string;
  literatureName: string;
  title: string;
  startDate: string;
  expectedEndDate: string;
  status: string;
  memos: BrewingMemoDTO[];
  mappingKey: string;
}

/** 양조 일지 상세 조회 응답 (200 OK) */
export interface BrewingLogDetailResponse {
  logId: number;
  recipeId: number;
  recipeTitle: string;
  literatureName: string;
  title: string;
  startDate: string;
  expectedEndDate: string;
  status: string;
  memos: BrewingMemoDTO[];
  mappingKey: string;
  updatedAt?: string; // 최근 수정일 (서버에서 추가될 경우 대응)
}

/** 양조 일지 목록 조회 응답 (200 OK) */
export type BrewingLogListResponse = BrewingApiResponse<BrewingLogDetailResponse[]>;

/** 공통 API 응답 구조 */
export interface BrewingApiResponse<T> {
  status: number;
  message: string;
  data: T;
}

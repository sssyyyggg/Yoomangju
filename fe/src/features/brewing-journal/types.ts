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

export type BrewingStage = {
  id: string;
  label: string;
  completed: boolean;
  current: boolean;
};

export type BrewingLogEntry = {
  id: string;
  date: string;        // ISO 날짜 문자열
  title: string;
  content: string;
  author?: string;
};

export type BrewingRecord = {
  id: string;
  name: string;           // 술 이름
  status: BrewingStatus;
  progress: number;        // 0 ~ 100 (%)
  recipe: string;          // 레시피 이름
  recipeSource?: string;   // 레시피 출처
  startDate: string;       // YYYY-MM-DD
  expectedEndDate: string; // YYYY-MM-DD
  volume: string;          // 예: "5L"
  memo?: string;
  stages: BrewingStage[];
  logs: BrewingLogEntry[];
  createdAt: string;
};

// ────────────────────────────────────────────────────────────────
// 양조 일지 생성 폼 타입 (모달에서 사용)
// ────────────────────────────────────────────────────────────────
export type BrewingFormData = {
  name: string;
  recipe: string;
  recipeSource: string;
  startDate: string;
  expectedEndDate: string;
  status: BrewingStatus;
  volume: string;
  memo: string;
};

// ────────────────────────────────────────────────────────────────
// API 연동 시 사용할 서비스 인터페이스 (미래 확장용)
// ────────────────────────────────────────────────────────────────
// export interface BrewingJournalService {
//   getAll(): Promise<BrewingRecord[]>;
//   getById(id: string): Promise<BrewingRecord>;
//   create(data: BrewingFormData): Promise<BrewingRecord>;
//   update(id: string, data: Partial<BrewingFormData>): Promise<BrewingRecord>;
//   delete(id: string): Promise<void>;
// }

// ────────────────────────────────────────────────────────────────
// 양조 일지 목업 데이터
// 백엔드 연동 전 프론트엔드 개발에 사용합니다.
// 추후 API 응답 형식에 맞게 교체합니다.
// ────────────────────────────────────────────────────────────────

import type { BrewingRecord } from './types';

export const MOCK_BREWING_RECORDS: BrewingRecord[] = [
  {
    id: 'brew-001',
    name: '한산 소곡주',
    status: 'fermenting',
    progress: 65,
    recipe: '전통 소곡주 100일 레시피',
    recipeSource: '한국전통주연구소',
    startDate: '2026-02-15',
    expectedEndDate: '2026-05-25',
    volume: '10L',
    memo: '첫 번째 시도. 누룩 비율을 조금 줄여서 시도해봄.',
    stages: [
      { id: 's1', label: '재료 준비', completed: true, current: false },
      { id: 's2', label: '밑술 담기', completed: true, current: false },
      { id: 's3', label: '덧술 담기', completed: true, current: false },
      { id: 's4', label: '1차 발효', completed: false, current: true },
      { id: 's5', label: '2차 발효', completed: false, current: false },
      { id: 's6', label: '숙성', completed: false, current: false },
      { id: 's7', label: '여과 · 완성', completed: false, current: false },
    ],
    logs: [
      {
        id: 'log-001-1',
        date: '2026-02-15',
        title: '담금 시작',
        content: '찹쌀 5kg, 누룩 800g으로 밑술을 담갔습니다. 온도 20°C에서 시작.',
        author: '나',
      },
      {
        id: 'log-001-2',
        date: '2026-02-22',
        title: '덧술 추가',
        content: '밑술 상태 양호. 기포가 활발히 올라옴. 덧술 찹쌀 10kg 추가.',
        author: '나',
      },
      {
        id: 'log-001-3',
        date: '2026-03-10',
        title: '중간 점검',
        content: '발효가 안정적으로 진행 중. 향이 좋게 올라오고 있음. 온도 유지 잘 됨.',
        author: '나',
      },
    ],
    createdAt: '2026-02-15T09:00:00Z',
  },
  {
    id: 'brew-002',
    name: '감홍로',
    status: 'aging',
    progress: 85,
    recipe: '평양 감홍로 전통 레시피',
    recipeSource: '조선왕조실록 기반 복원',
    startDate: '2026-01-05',
    expectedEndDate: '2026-04-30',
    volume: '5L',
    memo: '홍국을 넣어 붉은 빛깔을 냈습니다. 감초, 정향 추가.',
    stages: [
      { id: 's1', label: '재료 준비', completed: true, current: false },
      { id: 's2', label: '밑술 담기', completed: true, current: false },
      { id: 's3', label: '덧술 담기', completed: true, current: false },
      { id: 's4', label: '1차 발효', completed: true, current: false },
      { id: 's5', label: '2차 발효', completed: true, current: false },
      { id: 's6', label: '숙성', completed: false, current: true },
      { id: 's7', label: '여과 · 완성', completed: false, current: false },
    ],
    logs: [
      {
        id: 'log-002-1',
        date: '2026-01-05',
        title: '담금 시작',
        content: '멥쌀 3kg, 홍국 200g, 약재(감초·정향·진피) 준비 완료.',
        author: '나',
      },
      {
        id: 'log-002-2',
        date: '2026-02-01',
        title: '발효 완료',
        content: '기포가 잦아들고 맑은 원주가 보임. 붉은 빛깔이 아름답게 올라옴.',
        author: '나',
      },
      {
        id: 'log-002-3',
        date: '2026-03-01',
        title: '숙성 중',
        content: '저온 숙성 중. 향이 매우 복합적으로 변하고 있음. 기대됩니다.',
        author: '나',
      },
    ],
    createdAt: '2026-01-05T10:00:00Z',
  },
  {
    id: 'brew-003',
    name: '문배주',
    status: 'completed',
    progress: 100,
    recipe: '수수·조 문배주 전통법',
    recipeSource: '국가무형문화재 자료',
    startDate: '2025-11-01',
    expectedEndDate: '2026-02-01',
    volume: '8L',
    memo: '문배꽃 향이 독특하게 살아났습니다. 대성공!',
    stages: [
      { id: 's1', label: '재료 준비', completed: true, current: false },
      { id: 's2', label: '밑술 담기', completed: true, current: false },
      { id: 's3', label: '덧술 담기', completed: true, current: false },
      { id: 's4', label: '1차 발효', completed: true, current: false },
      { id: 's5', label: '2차 발효', completed: true, current: false },
      { id: 's6', label: '숙성', completed: true, current: false },
      { id: 's7', label: '여과 · 완성', completed: true, current: false },
    ],
    logs: [
      {
        id: 'log-003-1',
        date: '2025-11-01',
        title: '담금 시작',
        content: '수수 4kg, 조 2kg, 밀누룩 1.5kg으로 시작.',
        author: '나',
      },
      {
        id: 'log-003-2',
        date: '2025-12-15',
        title: '발효 완료',
        content: '발효가 성공적으로 완료됨.',
        author: '나',
      },
      {
        id: 'log-003-3',
        date: '2026-02-01',
        title: '완성!',
        content: '문배꽃 향이 은은하게 올라오는 훌륭한 문배주 완성! 알코올 도수 약 40도.',
        author: '나',
      },
    ],
    createdAt: '2025-11-01T08:00:00Z',
  },
];

export const STATUS_LABEL: Record<string, string> = {
  preparing: '준비 중',
  fermenting: '발효 중',
  aging: '숙성 중',
  completed: '완성',
  failed: '실패',
};

export const STATUS_COLOR: Record<string, { bg: string; text: string; border: string }> = {
  preparing:  { bg: '#fef3c7', text: '#92400e', border: '#fde68a' },
  fermenting: { bg: '#dbeafe', text: '#1e40af', border: '#bfdbfe' },
  aging:      { bg: '#ede9fe', text: '#5b21b6', border: '#ddd6fe' },
  completed:  { bg: '#d1fae5', text: '#065f46', border: '#a7f3d0' },
  failed:     { bg: '#fee2e2', text: '#991b1b', border: '#fecaca' },
};

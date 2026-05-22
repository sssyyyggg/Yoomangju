import type { BrewingLogDetailResponse, BrewingRecord, BrewingStatus } from './types';

/** 시작일로부터 경과한 일수를 계산합니다. */
export function calcElapsedDays(startDate: string): number {
  if (!startDate) return 0;
  const start = new Date(startDate.replace(/-/g, '/')); // 시간대 오차 방지를 위한 포맷 변경
  const now = new Date();
  start.setHours(0, 0, 0, 0);
  now.setHours(0, 0, 0, 0);
  // 시작한 당일을 1일차로 보고 싶다면 +1을 할 수 있습니다. 
  // 현재는 '지난 시간' 기준이므로 당일은 0입니다.
  return Math.max(0, Math.floor((now.getTime() - start.getTime()) / 86400000));
}

/** 완성 예정일까지 남은 일수를 계산합니다. (음수면 초과) */
export function calcRemainDays(endDate: string): number {
  if (!endDate) return 0;
  const end = new Date(endDate.replace(/-/g, '/'));
  const now = new Date();
  end.setHours(0, 0, 0, 0);
  now.setHours(0, 0, 0, 0);
  return Math.floor((end.getTime() - now.getTime()) / 86400000);
}

/** 날짜 문자열을 'YYYY.MM.DD' 형식으로 포맷합니다. */
export function formatDate(dateStr: string): string {
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return `${d.getFullYear()}.${String(d.getMonth() + 1).padStart(2, '0')}.${String(d.getDate()).padStart(2, '0')}`;
}

/** 백엔드 상태값을 프론트엔드 상태값으로 변환 */
export function mapApiStatus(apiStatus: string): BrewingStatus {
  switch (apiStatus) {
    case 'IN_PROGRESS': return 'fermenting';
    case 'COMPLETED': return 'completed';
    case 'PREPARING': return 'preparing';
    default: return 'fermenting';
  }
}

/** 백엔드 데이터를 프론트엔드 레코드로 변환 */
export function mapApiToRecord(apiData: BrewingLogDetailResponse): BrewingRecord {
  const status = mapApiStatus(apiData.status);
  const startDate = apiData.startDate;
  const expectedEndDate = apiData.expectedEndDate;
  return {
    id: String(apiData.logId),
    name: apiData.title,
    status: status,
    recipeId: apiData.recipeId,
    recipe: apiData.recipeTitle,
    recipeSource: apiData.literatureName,
    literatureName: apiData.literatureName,
    startDate: startDate,
    expectedEndDate: expectedEndDate,
    memo: '',
    progress: 0,
    volume: "0L",
    stages: [],
    logs: apiData.memos && apiData.memos.length > 0
      ? apiData.memos.map(memo => {
          let overrideDate = memo.createdAt;
          // '양조 시작'이나 '양조 준비' 자동 생성 메모는 실제 생성 시간이 아니라 일지의 시작일을 날짜로 표시
          if (memo.title === '양조 시작' || memo.title === '양조 준비') {
            overrideDate = startDate;
          }
          return {
            id: String(memo.memoId),
            date: overrideDate,
            title: memo.title || '양조 기록',
            content: memo.content,
            author: '나',
          };
        })
      : [
          {
            id: `init-${apiData.logId}`,
            date: startDate,
            title: '양조 시작',
            content: '전통주 양조를 시작했습니다.',
            author: '나',
          }
        ],
    createdAt: apiData.updatedAt || startDate,
    mappingKey: apiData.mappingKey,
  };
}


// ────────────────────────────────────────────────────────────────
// 양조 일지 유틸 함수
// ────────────────────────────────────────────────────────────────

/** 시작일로부터 경과한 일수를 계산합니다. */
export function calcElapsedDays(startDate: string): number {
  const start = new Date(startDate);
  return Math.floor((Date.now() - start.getTime()) / 86400000);
}

/** 완성 예정일까지 남은 일수를 계산합니다. (음수면 초과) */
export function calcRemainDays(endDate: string): number {
  const end = new Date(endDate);
  return Math.floor((end.getTime() - Date.now()) / 86400000);
}

/** 날짜 문자열을 'YYYY.MM.DD' 형식으로 포맷합니다. */
export function formatDate(dateStr: string): string {
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return `${d.getFullYear()}.${String(d.getMonth() + 1).padStart(2, '0')}.${String(d.getDate()).padStart(2, '0')}`;
}

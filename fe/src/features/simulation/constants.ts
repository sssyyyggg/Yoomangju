export const SIMULATION_SEARCH_DEBOUNCE_MS = 300;
export const SIMULATION_INGREDIENT_MIN = 0;
export const SIMULATION_INGREDIENT_MAX = 1000;

export const SIMULATION_STEPS = [
  { id: 1, title: "레시피 선택", compactTitle: "레시피" },
  { id: 2, title: "재료 및 용량", compactTitle: "재료" },
  { id: 3, title: "환경 설정", compactTitle: "환경" },
  { id: 4, title: "시뮬레이션", compactTitle: "실행" },
] as const;

export const FERMENTATION_PHASES = ["준비", "초기 발효", "중기 발효", "숙성", "완료"] as const;

export const BROWN_CTA_CLASS =
  "inline-flex items-center justify-center gap-2 rounded-2xl bg-[#6b4320] text-sm font-bold text-white shadow-[0_10px_20px_rgba(94,65,35,0.2)] transition hover:bg-[#4f321a]";

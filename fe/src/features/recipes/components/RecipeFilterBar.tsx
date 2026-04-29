import React, { useMemo } from 'react';
import type { RecipeFilters } from '../types';
import { FILTER_OPTIONS, FILTER_LABELS, FILTER_ALL } from '../types';
import SourceSearchDropdown from './SourceSearchDropdown';
import { useLiteratures } from '../hooks';

// ─────────────────────────────────────────────
// RecipeFilterBar — 카테고리 필터 행
// ─────────────────────────────────────────────

interface RecipeFilterBarProps {
  filters: RecipeFilters;
  onFilterChange: (key: keyof RecipeFilters, value: any) => void;
  isOpen: boolean;
  onToggle: () => void;
}

// source_name은 별도 Searchable Dropdown으로 처리하므로 여기서는 제외
const FILTER_KEYS = (Object.keys(FILTER_OPTIONS) as Array<keyof RecipeFilters>).filter(
  (k) => k !== 'source_name'
);

const RecipeFilterBar: React.FC<RecipeFilterBarProps> = ({
  filters,
  onFilterChange,
  isOpen,
  onToggle,
}) => {
  const { data: literatureRes } = useLiteratures();
  
  const literatureOptions = useMemo(() => {
    if (!literatureRes?.data) return [];
    return literatureRes.data.map((lit) => lit.title);
  }, [literatureRes]);

  return (
    <div
      className={`bg-white rounded-2xl border border-[#eee8df] shadow-[0_2px_12px_rgba(139,115,85,0.06)] transition-[border-radius] duration-300 ${isOpen ? 'overflow-visible' : 'overflow-hidden'}`}
    >
      {/* 필터 행들 (접힘/펼침) */}
      <div
        className={`transition-[max-height] duration-[350ms] ease-[cubic-bezier(0.4,0,0.2,1)] ${isOpen ? 'max-h-[800px] overflow-visible' : 'max-h-0 overflow-hidden'}`}
      >
        <div className="pt-5 px-6 pb-2">
          {FILTER_KEYS.map((key) => (
            <div
              key={key}
              className="flex items-center gap-3 mb-3"
            >
              {/* 필터 레이블 */}
              <span className="text-[13px] font-bold text-[#7a5a30] min-w-[64px] shrink-0">
                {FILTER_LABELS[key]}
              </span>

              {/* 필터 옵션 버튼들 */}
              <div className="flex flex-wrap gap-[6px]">
                {FILTER_OPTIONS[key].map((option) => {
                  const currentValues = filters[key] as string[];
                  const isActive = currentValues.includes(option);
                  return (
                    <button
                      key={option}
                      type="button"
                      onClick={() => onFilterChange(key, option)}
                      className={`cursor-pointer px-[14px] py-[5px] rounded-full text-[13px] transition-all duration-200 ease-in-out tracking-tight ${
                        isActive
                          ? 'font-bold !bg-[#C4956A] !text-white shadow-md shadow-[#C4956A]/40'
                          : 'font-medium bg-transparent text-[#7a6050] hover:bg-[#8B7355]/10'
                      }`}
                    >
                      {option}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
          {/* 문헌 출처 행 — SourceSearchDropdown */}
          <div className="flex items-center gap-3 mb-3">
            <span className="text-[13px] font-bold text-[#7a5a30] min-w-[64px] shrink-0">
              {FILTER_LABELS['source_name']}
            </span>
            <SourceSearchDropdown
              options={literatureOptions}
              value={filters.source_name}
              onChange={(val) => onFilterChange('source_name', val)}
            />
          </div>
        </div>

        {/* 구분선 */}
        <div className="h-[1px] bg-[#f0ece4] mx-6" />
      </div>

      {/* 토글 버튼 */}
      <button
        type="button"
        onClick={onToggle}
        className="w-full bg-transparent cursor-pointer py-3 flex items-center justify-center gap-[6px] text-[13px] font-semibold text-[#7a6050] transition-colors duration-150 hover:bg-[rgba(196,149,106,0.05)]"
      >
        {isOpen ? '카테고리 닫기' : '카테고리 열기'}
        <span className={`inline-block transition-transform duration-300 text-[12px] ${isOpen ? 'rotate-180' : 'rotate-0'}`}>
          ∧
        </span>
      </button>
    </div>
  );
};

// 필터 초기값 헬퍼
export const createDefaultFilters = (): RecipeFilters => ({
  season: [FILTER_ALL],
  category_type: [FILTER_ALL],
  category_grain: [FILTER_ALL],
  category_mash: [FILTER_ALL],
  source_name: FILTER_ALL,  // 문헌 출처 초기값
});

export default RecipeFilterBar;

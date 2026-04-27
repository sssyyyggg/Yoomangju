import React from 'react';
import type { RecipeFilters } from '../types';
import { FILTER_OPTIONS, FILTER_LABELS, FILTER_ALL, SOURCE_NAMES } from '../types';
import SourceSearchDropdown from './SourceSearchDropdown';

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
  return (
    <div
      style={{
        background: '#fff',
        borderRadius: '16px',
        border: '1px solid #eee8df',
        boxShadow: '0 2px 12px rgba(139,115,85,0.06)',
        overflow: isOpen ? 'visible' : 'hidden', // isOpen일 때 visible로 변경하여 드롭다운이 보이도록 함
        transition: 'border-radius 0.3s',
      }}
    >
      {/* 필터 행들 (접힘/펼침) */}
      <div
        style={{
          maxHeight: isOpen ? '800px' : '0', // 충분한 높이 확보
          overflow: isOpen ? 'visible' : 'hidden', // 내부도 visible로 변경
          transition: 'max-height 0.35s cubic-bezier(0.4, 0, 0.2, 1)',
        }}
      >
        <div style={{ padding: '20px 24px 8px' }}>
          {FILTER_KEYS.map((key) => (
            <div
              key={key}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                marginBottom: '12px',
              }}
            >
              {/* 필터 레이블 */}
              <span
                style={{
                  fontSize: '13px',
                  fontWeight: 700,
                  color: '#7a5a30',
                  minWidth: '64px',
                  flexShrink: 0,
                }}
              >
                {FILTER_LABELS[key]}
              </span>

              {/* 필터 옵션 버튼들 */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                {FILTER_OPTIONS[key].map((option) => {
                  const currentValues = filters[key] as string[];
                  const isActive = currentValues.includes(option);
                  return (
                    <button
                      key={option}
                      type="button"
                      onClick={() => {
                        let nextValue: string[];
                        if (option === FILTER_ALL) {
                          nextValue = [FILTER_ALL];
                        } else {
                          const filtered = currentValues.filter(v => v !== FILTER_ALL);
                          if (isActive) {
                            nextValue = filtered.filter(v => v !== option);
                            if (nextValue.length === 0) nextValue = [FILTER_ALL];
                          } else {
                            nextValue = [...filtered, option];
                          }
                        }
                        onFilterChange(key, nextValue);
                      }}
                      style={{
                        border: 'none',
                        cursor: 'pointer',
                        padding: '5px 14px',
                        borderRadius: '99px',
                        fontSize: '13px',
                        fontWeight: isActive ? 700 : 500,
                        transition: 'all 0.18s ease',
                        background: isActive
                          ? 'linear-gradient(135deg, #C4956A, #a07040)'
                          : 'transparent',
                        color: isActive ? '#fff' : '#7a6050',
                        boxShadow: isActive ? '0 2px 8px rgba(196,149,106,0.35)' : 'none',
                        letterSpacing: '-0.01em',
                      }}
                    >
                      {option}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
          {/* 문헌 출처 행 — SourceSearchDropdown */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '12px',
              marginBottom: '12px',
            }}
          >
            <span
              style={{
                fontSize: '13px',
                fontWeight: 700,
                color: '#7a5a30',
                minWidth: '64px',
                flexShrink: 0,
              }}
            >
              {FILTER_LABELS['source_name']}
            </span>
            <SourceSearchDropdown
              options={SOURCE_NAMES}
              value={filters.source_name}
              onChange={(val) => onFilterChange('source_name', val)}
            />
          </div>
        </div>

        {/* 구분선 */}
        <div style={{ height: '1px', background: '#f0ece4', margin: '0 24px' }} />
      </div>

      {/* 토글 버튼 */}
      <button
        type="button"
        onClick={onToggle}
        style={{
          width: '100%',
          background: 'none',
          border: 'none',
          cursor: 'pointer',
          padding: '12px 0',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '6px',
          fontSize: '13px',
          fontWeight: 600,
          color: '#7a6050',
          transition: 'background 0.15s',
        }}
        onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(196,149,106,0.05)')}
        onMouseLeave={(e) => (e.currentTarget.style.background = 'none')}
      >
        {isOpen ? '카테고리 닫기' : '카테고리 열기'}
        <span
          style={{
            display: 'inline-block',
            transition: 'transform 0.3s ease',
            transform: isOpen ? 'rotate(180deg)' : 'rotate(0deg)',
            fontSize: '12px',
          }}
        >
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

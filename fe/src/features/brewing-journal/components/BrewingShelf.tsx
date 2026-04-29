import React from 'react';
import type { BrewingRecord } from '../types';
import JarItem, { AddJarButton } from './JarItem';
const shelfImg = '/assets/images/shelf.png';

// ────────────────────────────────────────────────────────────────
// BrewingShelf - 양조 선반 (왼쪽 패널)
// ────────────────────────────────────────────────────────────────

export type ShelfFilter = 'active' | 'completed';

interface BrewingShelfProps {
  records: BrewingRecord[];           // 이미 필터링된 목록
  allCount: { active: number; completed: number }; // 전체 카운트 (배지용)
  activeFilter: ShelfFilter;
  onFilterChange: (filter: ShelfFilter) => void;
  selectedId: string | null;
  onSelect: (id: string) => void;
  onAddNew: () => void;
}

const JARS_PER_ROW = 3;

// 선반 이미지(shelf.png)의 실제 각 층의 Y 좌표(상단 기준 %)
// 실제 이미지 비율을 측정한 결과, 선반선은 정확히 28%, 53%, 78% 위치에 있습니다.
const SHELF_Y_POSITIONS = [
  24, // 1단
  41.7, // 2단
  59.6, // 3단
  77.4, // 4단
  95.2, // 5단
];

// 한 행에 항아리들을 일정하게 분배하기 위한 X축 위치 (좌측 기준 %)
const SHELF_X_POSITIONS = [28, 50, 72];

const BrewingShelf: React.FC<BrewingShelfProps> = ({
  records,
  allCount,
  activeFilter,
  onFilterChange,
  selectedId,
  onSelect,
  onAddNew,
}) => {
  const allItems = [...records, 'add' as const];

  // ── 페이지네이션 로직 ──
  const itemsPerPage = JARS_PER_ROW * SHELF_Y_POSITIONS.length; // 15개 (3x5)
  const totalPages = Math.ceil(allItems.length / itemsPerPage);
  const [currentPage, setCurrentPage] = React.useState(0);

  // 필터나 레코드가 변경되면 1페이지로 리셋
  React.useEffect(() => {
    setCurrentPage(0);
  }, [records.length, activeFilter]);

  const currentPageItems = allItems.slice(
    currentPage * itemsPerPage,
    (currentPage + 1) * itemsPerPage
  );

  return (
    <div
      className="flex flex-col h-full relative bg-no-repeat"
      style={{
        backgroundImage: `url(${shelfImg})`,
        backgroundSize: '100% calc(100% - 60px)',
        backgroundPosition: 'center bottom',
      }}
    >
      {/* 헤더 */}
      <div className="px-5 py-4 bg-[#fdf8f2]/90 backdrop-blur-[8px] border-b border-[#e8d5b8]/60 relative z-20 flex items-center justify-between">
        {/* 선반 제목 */}
        <div className="flex items-center gap-2">
          <span className="text-[18px]">🏺</span>
          <h2 className="m-0 text-[16px] font-extrabold text-[#3a2010] tracking-[-0.03em]">
            나의 양조 선반
          </h2>
        </div>

        {/* 미완성 / 완성 필터 (우측 작은 버튼형) */}
        <div className="flex gap-1 bg-[#f0e8d8] p-0.5 rounded-lg">
          {(['active', 'completed'] as ShelfFilter[]).map((filter) => {
            const isActive = activeFilter === filter;
            const label = filter === 'active' ? '미완성' : '완성';
            const count = filter === 'active' ? allCount.active : allCount.completed;
            return (
              <button
                key={filter}
                onClick={() => onFilterChange(filter)}
                className={`border-none rounded-md cursor-pointer text-[11px] font-extrabold py-1 px-2 transition-all duration-200 ease-[cubic-bezier(0.4,0,0.2,1)] flex items-center gap-1 font-inherit ${isActive ? 'bg-white text-[#C4956A] shadow-[0_2px_4px_rgba(0,0,0,0.05)]' : 'bg-transparent text-[#9a7a55] shadow-none'}`}
              >
                {label}
                <span className={`text-[9px] opacity-80 px-1 rounded min-w-[14px] ${isActive ? 'bg-[#fdf0e0]' : 'bg-[#9a7a55]/10'}`}>
                  {count}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* ── 페이지네이션 컨트롤 (선반 최상단 프레임 영역) ── */}
      {totalPages > 1 && (
        <div className="absolute top-[78px] left-1/2 -translate-x-1/2 flex items-center gap-3 z-15 bg-[#3a2010]/65 backdrop-blur-[2px] px-3 py-[3px] rounded-2xl text-[#e8d5b8] text-[11px] font-bold shadow-[inset_0_2px_6px_rgba(0,0,0,0.3)] border border-[#e8d5b8]/10">
          <button
            onClick={() => setCurrentPage((p) => Math.max(0, p - 1))}
            disabled={currentPage === 0}
            className={`bg-transparent border-none p-0 flex items-center text-[12px] transition-colors duration-200 ${currentPage === 0 ? 'text-[#e8d5b8]/20 cursor-default' : 'text-[#e8d5b8] cursor-pointer'}`}
          >
            ◀
          </button>
          <span className="tracking-[1px]">
            {currentPage + 1} / {totalPages}
          </span>
          <button
            onClick={() => setCurrentPage((p) => Math.min(totalPages - 1, p + 1))}
            disabled={currentPage === totalPages - 1}
            className={`bg-transparent border-none p-0 flex items-center text-[12px] transition-colors duration-200 ${currentPage === totalPages - 1 ? 'text-[#e8d5b8]/20 cursor-default' : 'text-[#e8d5b8] cursor-pointer'}`}
          >
            ▶
          </button>
        </div>
      )}

      {/* 선반 영역 (항아리 나열) - Absolute Positioning */}
      <div className="absolute inset-0 pointer-events-none z-10">
        {currentPageItems.map((item, idx) => {
          const rowIdx = Math.floor(idx / JARS_PER_ROW);
          const colIdx = idx % JARS_PER_ROW;
          
          if (rowIdx >= SHELF_Y_POSITIONS.length) return null;

          const topPercent = SHELF_Y_POSITIONS[rowIdx];
          const leftPercent = SHELF_X_POSITIONS[colIdx];

          return (
            <div
              key={item === 'add' ? `add-${idx}` : item.id}
              className="absolute -translate-x-1/2 -translate-y-full pointer-events-auto"
              style={{
                // 이미지가 위에서 60px 내려갔으므로, 항아리 위치도 그 비율에 맞춰 정확히 이동시킵니다.
                top: `calc(60px + (100% - 60px) * (${topPercent} / 100))`,
                left: `${leftPercent}%`,
              }}
            >
              {item === 'add' ? (
                <AddJarButton onClick={onAddNew} />
              ) : (
                <JarItem
                  record={item}
                  isSelected={selectedId === item.id}
                  onClick={() => onSelect(item.id)}
                />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default BrewingShelf;

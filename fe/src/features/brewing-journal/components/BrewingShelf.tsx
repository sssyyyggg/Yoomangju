import React from 'react';
import type { BrewingRecord } from '../types';
import JarItem, { AddJarButton } from './JarItem';
import shelfImg from '@/assets/images/shelf.png';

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
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        backgroundImage: `url(${shelfImg})`,
        backgroundSize: '100% calc(100% - 60px)',
        backgroundPosition: 'center bottom',
        backgroundRepeat: 'no-repeat',
        position: 'relative',
      }}
    >
      {/* 헤더 */}
      <div
        style={{
          padding: '16px 20px',
          background: 'rgba(253, 248, 242, 0.9)',
          backdropFilter: 'blur(8px)',
          borderBottom: '1px solid rgba(232, 213, 184, 0.6)',
          position: 'relative',
          zIndex: 20,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        {/* 선반 제목 */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '18px' }}>🏺</span>
          <h2 style={{ margin: 0, fontSize: '16px', fontWeight: 800, color: '#3a2010', letterSpacing: '-0.03em' }}>
            나의 양조 선반
          </h2>
        </div>

        {/* 미완성 / 완성 필터 (우측 작은 버튼형) */}
        <div style={{ display: 'flex', gap: '4px', background: '#f0e8d8', padding: '2px', borderRadius: '8px' }}>
          {(['active', 'completed'] as ShelfFilter[]).map((filter) => {
            const isActive = activeFilter === filter;
            const label = filter === 'active' ? '미완성' : '완성';
            const count = filter === 'active' ? allCount.active : allCount.completed;
            return (
              <button
                key={filter}
                onClick={() => onFilterChange(filter)}
                style={{
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '11px',
                  fontWeight: 800,
                  padding: '4px 8px',
                  transition: 'all 0.2s cubic-bezier(0.4, 0, 0.2, 1)',
                  background: isActive ? '#fff' : 'transparent',
                  color: isActive ? '#C4956A' : '#9a7a55',
                  boxShadow: isActive ? '0 2px 4px rgba(0,0,0,0.05)' : 'none',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  fontFamily: 'inherit',
                }}
              >
                {label}
                <span
                  style={{
                    fontSize: '9px',
                    opacity: 0.8,
                    background: isActive ? '#fdf0e0' : 'rgba(154, 122, 85, 0.1)',
                    padding: '0 4px',
                    borderRadius: '4px',
                    minWidth: '14px',
                  }}
                >
                  {count}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* ── 페이지네이션 컨트롤 (선반 최상단 프레임 영역) ── */}
      {totalPages > 1 && (
        <div
          style={{
            position: 'absolute',
            top: '78px', // 선반 이미지 윗부분 프레임 위치
            left: '50%',
            transform: 'translateX(-50%)',
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            zIndex: 15,
            background: 'rgba(58, 32, 16, 0.65)',
            backdropFilter: 'blur(2px)',
            padding: '3px 12px',
            borderRadius: '16px',
            color: '#e8d5b8',
            fontSize: '11px',
            fontWeight: 700,
            boxShadow: '0 2px 6px rgba(0,0,0,0.3) inset',
            border: '1px solid rgba(232, 213, 184, 0.1)',
          }}
        >
          <button
            onClick={() => setCurrentPage((p) => Math.max(0, p - 1))}
            disabled={currentPage === 0}
            style={{
              background: 'none', border: 'none', padding: 0,
              color: currentPage === 0 ? 'rgba(232, 213, 184, 0.2)' : '#e8d5b8',
              cursor: currentPage === 0 ? 'default' : 'pointer',
              display: 'flex', alignItems: 'center',
              fontSize: '12px', transition: 'color 0.2s',
            }}
          >
            ◀
          </button>
          <span style={{ letterSpacing: '1px' }}>
            {currentPage + 1} / {totalPages}
          </span>
          <button
            onClick={() => setCurrentPage((p) => Math.min(totalPages - 1, p + 1))}
            disabled={currentPage === totalPages - 1}
            style={{
              background: 'none', border: 'none', padding: 0,
              color: currentPage === totalPages - 1 ? 'rgba(232, 213, 184, 0.2)' : '#e8d5b8',
              cursor: currentPage === totalPages - 1 ? 'default' : 'pointer',
              display: 'flex', alignItems: 'center',
              fontSize: '12px', transition: 'color 0.2s',
            }}
          >
            ▶
          </button>
        </div>
      )}

      {/* 선반 영역 (항아리 나열) - Absolute Positioning */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          pointerEvents: 'none', // 이 영역 자체는 클릭 이벤트를 막고 안쪽 항아리만 받도록
          zIndex: 10,
        }}
      >
        {currentPageItems.map((item, idx) => {
          const rowIdx = Math.floor(idx / JARS_PER_ROW);
          const colIdx = idx % JARS_PER_ROW;
          
          if (rowIdx >= SHELF_Y_POSITIONS.length) return null;

          const topPercent = SHELF_Y_POSITIONS[rowIdx];
          const leftPercent = SHELF_X_POSITIONS[colIdx];

          return (
            <div
              key={item === 'add' ? `add-${idx}` : item.id}
              style={{
                position: 'absolute',
                // 이미지가 위에서 60px 내려갔으므로, 항아리 위치도 그 비율에 맞춰 정확히 이동시킵니다.
                top: `calc(60px + (100% - 60px) * (${topPercent} / 100))`,
                left: `${leftPercent}%`,
                transform: 'translate(-50%, -100%)', // 항아리의 중앙 하단이 (left, top) 좌표에 오도록!
                pointerEvents: 'auto', // 항아리는 클릭 가능하도록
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

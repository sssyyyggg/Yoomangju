import React from 'react';

// ─────────────────────────────────────────────
// RecipePagination — 페이지네이션 컨트롤
// 추후: 백엔드 total/page/pageSize 파라미터와 연동
// ─────────────────────────────────────────────

interface RecipePaginationProps {
  currentPage: number;
  totalPages: number;
  onPageChange: (page: number) => void;
}

const RecipePagination: React.FC<RecipePaginationProps> = ({
  currentPage,
  totalPages,
  onPageChange,
}) => {
  if (totalPages <= 1) return null;

  // 최대 5개 페이지 버튼 표시
  const getPageNumbers = (): number[] => {
    const delta = 2;
    const start = Math.max(1, currentPage - delta);
    const end = Math.min(totalPages, currentPage + delta);
    return Array.from({ length: end - start + 1 }, (_, i) => start + i);
  };

  const pages = getPageNumbers();

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: '6px',
        padding: '32px 0 16px',
      }}
    >
      {/* 이전 버튼 */}
      <PageBtn
        label="‹"
        onClick={() => onPageChange(currentPage - 1)}
        disabled={currentPage === 1}
      />

      {/* 첫 페이지 */}
      {pages[0] > 1 && (
        <>
          <PageBtn label="1" onClick={() => onPageChange(1)} active={currentPage === 1} />
          {pages[0] > 2 && <span style={{ color: '#bba88a', fontSize: '13px' }}>…</span>}
        </>
      )}

      {/* 중간 페이지 번호들 */}
      {pages.map((p) => (
        <PageBtn
          key={p}
          label={String(p)}
          onClick={() => onPageChange(p)}
          active={currentPage === p}
        />
      ))}

      {/* 마지막 페이지 */}
      {pages[pages.length - 1] < totalPages && (
        <>
          {pages[pages.length - 1] < totalPages - 1 && (
            <span style={{ color: '#bba88a', fontSize: '13px' }}>…</span>
          )}
          <PageBtn
            label={String(totalPages)}
            onClick={() => onPageChange(totalPages)}
            active={currentPage === totalPages}
          />
        </>
      )}

      {/* 다음 버튼 */}
      <PageBtn
        label="›"
        onClick={() => onPageChange(currentPage + 1)}
        disabled={currentPage === totalPages}
      />
    </div>
  );
};

// ── 개별 페이지 버튼 ──────────────────────────
interface PageBtnProps {
  label: string;
  onClick: () => void;
  active?: boolean;
  disabled?: boolean;
}

const PageBtn: React.FC<PageBtnProps> = ({ label, onClick, active, disabled }) => {
  const [hovered, setHovered] = React.useState(false);

  const handleClick = (e: React.MouseEvent<HTMLButtonElement>) => {
    e.preventDefault();
    e.stopPropagation(); // 이벤트가 위로 전파되거나 다른 요소에 영향을 주지 않도록 차단
    onClick();
  };

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={disabled}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        width: '36px',
        height: '36px',
        borderRadius: '50%',
        border: 'none',
        cursor: disabled ? 'default' : 'pointer',
        fontSize: '14px',
        fontWeight: active ? 800 : 500,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        transition: 'all 0.18s ease',
        background: active
          ? 'linear-gradient(135deg, #C4956A, #a07040)'
          : hovered && !disabled
          ? 'rgba(196,149,106,0.12)'
          : 'transparent',
        color: active
          ? '#fff'
          : disabled
          ? '#d5c8ba'
          : hovered
          ? '#8a5a28'
          : '#7a6050',
        boxShadow: active ? '0 2px 8px rgba(196,149,106,0.3)' : 'none',
      }}
    >
      {label}
    </button>
  );
};

export default RecipePagination;

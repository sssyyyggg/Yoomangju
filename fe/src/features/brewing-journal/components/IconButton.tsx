import React, { useState } from 'react';

// ────────────────────────────────────────────────────────────────
// IconButton — 소형 아이콘 버튼 (편집/삭제 등에 공통으로 사용)
// ────────────────────────────────────────────────────────────────
interface IconButtonProps {
  icon: string;
  title: string;
  onClick: () => void;
  danger?: boolean;
}

const IconButton: React.FC<IconButtonProps> = ({ icon, title, onClick, danger }) => {
  const [hovered, setHovered] = useState(false);
  return (
    <button
      type="button"
      title={title}
      aria-label={title}
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        background: hovered ? (danger ? '#fff0f0' : '#f5f0eb') : 'none',
        border: 'none', cursor: 'pointer',
        width: '22px', height: '22px', borderRadius: '6px',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: '12px', padding: 0, transition: 'background 0.15s',
      }}
    >
      {icon}
    </button>
  );
};

export default IconButton;

import React from 'react';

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
  const [hovered, setHovered] = React.useState(false);
  return (
    <button
      type="button"
      title={title}
      aria-label={title}
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      className={`border-none cursor-pointer w-[22px] h-[22px] rounded-[6px] flex items-center justify-center text-[12px] p-0 transition-colors duration-150 ${
        hovered ? (danger ? 'bg-[#fff0f0]' : 'bg-[#f5f0eb]') : 'bg-transparent'
      }`}
    >
      {icon}
    </button>
  );
};

export default IconButton;

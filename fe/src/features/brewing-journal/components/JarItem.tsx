import React from 'react';
import type { BrewingRecord } from '../types';
import jarImg from '@/assets/images/jar.webp';

// ────────────────────────────────────────────────────────────────
// JarItem - 선반 위에 놓이는 항아리 하나
// ────────────────────────────────────────────────────────────────

interface JarItemProps {
  record: BrewingRecord;
  isSelected: boolean;
  onClick: () => void;
}

const JarItem: React.FC<JarItemProps> = ({ record, isSelected, onClick }) => {
  return (
    <div
      onClick={onClick}
      className={`relative flex flex-col items-center cursor-pointer transition-transform duration-200 ease-out ${isSelected ? '-translate-y-2 scale-105 drop-shadow-[0_8px_16px_rgba(139,90,43,0.4)]' : 'translate-y-0 scale-100 drop-shadow-[0_2px_4px_rgba(0,0,0,0.15)]'}`}
      title={record.name}
    >
      {/* 항아리 이미지 */}
      <div className="relative w-16 h-[78px]">
        <img
          src={jarImg}
          alt={record.name}
          className="w-full h-full object-contain [image-rendering:auto]"
        />
        {/* 선택 표시 링 */}
        {isSelected && (
          <div className="absolute -inset-1 rounded-[50%_50%_40%_40%] border-2 border-[#C4956A] pointer-events-none" />
        )}
      </div>

      {/* 항아리 라벨 */}
      <div
        className={`absolute top-[80%] mt-0 z-10 rounded px-1.5 py-0.5 text-[10px] font-semibold max-w-[72px] text-center whitespace-nowrap overflow-hidden text-ellipsis shadow-[0_1px_3px_rgba(0,0,0,0.1)] tracking-[-0.02em] transition-all duration-200 ease-out ${isSelected ? 'bg-gradient-to-br from-[#C4956A] to-[#a07040] border border-[#C4956A] text-white' : 'bg-[rgba(255,250,240,0.92)] border border-[#e8d5b8] text-[#5c3d1e]'}`}
      >
        {record.name}
      </div>
    </div>
  );
};

// ────────────────────────────────────────────────────────────────
// AddJarButton - 새 양조 추가용 점선 항아리 버튼
// ────────────────────────────────────────────────────────────────

interface AddJarButtonProps {
  onClick: () => void;
}

export const AddJarButton: React.FC<AddJarButtonProps> = ({ onClick }) => {
  return (
    <div
      onClick={onClick}
      className="relative flex flex-col items-center cursor-pointer transition-transform duration-200 ease-out hover:-translate-y-1 group"
      title="새 양조 일지 추가"
    >
      {/* 점선 항아리 SVG */}
      <svg
        width="64"
        height="78"
        viewBox="0 0 64 78"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="transition-all duration-200 ease-out"
      >
        {/* 항아리 몸체 (점선) - 전통 항아리 형태 */}
        <path
          d="M18 14 C14 14 10 16 9 22 C7 32 6 42 6 50 C6 62 14 74 32 74 C50 74 58 62 58 50 C58 42 57 32 55 22 C54 16 50 14 46 14 Z"
          className="stroke-[#b89a78] group-hover:stroke-[#C4956A] fill-[rgba(184,154,120,0.05)] group-hover:fill-[rgba(196,149,106,0.08)]"
          strokeWidth="1.5"
          strokeDasharray="5 3"
          strokeLinejoin="round"
        />
        {/* 항아리 목 */}
        <path
          d="M20 14 C20 10 22 6 26 5 L38 5 C42 6 44 10 44 14"
          className="stroke-[#b89a78] group-hover:stroke-[#C4956A]"
          strokeWidth="1.5"
          strokeDasharray="5 3"
          fill="none"
        />
        {/* 항아리 입구 테두리 */}
        <ellipse
          cx="32"
          cy="5"
          rx="8"
          ry="2"
          className="stroke-[#b89a78] group-hover:stroke-[#C4956A]"
          strokeWidth="1.5"
          strokeDasharray="4 2"
          fill="none"
        />
        {/* 플러스 아이콘 */}
        <line
          x1="32"
          y1="36"
          x2="32"
          y2="52"
          className="stroke-[#b89a78] group-hover:stroke-[#C4956A]"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        <line
          x1="24"
          y1="44"
          x2="40"
          y2="44"
          className="stroke-[#b89a78] group-hover:stroke-[#C4956A]"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
      </svg>

      <div className="absolute top-full mt-1.5 text-[10px] font-semibold text-[#b89a78] group-hover:text-[#C4956A] transition-colors duration-200 ease-out tracking-[-0.01em]">
        새 양조 추가
      </div>
    </div>
  );
};

export default JarItem;

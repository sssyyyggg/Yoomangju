import React from 'react';
import type { BrewingRecord } from '../types';
import jarImg from '@/assets/images/jar.png';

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
      style={{
        position: 'relative',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        cursor: 'pointer',
        transition: 'transform 0.2s ease',
        transform: isSelected ? 'translateY(-8px) scale(1.06)' : 'translateY(0) scale(1)',
        filter: isSelected
          ? 'drop-shadow(0 8px 16px rgba(139, 90, 43, 0.4))'
          : 'drop-shadow(0 2px 4px rgba(0,0,0,0.15))',
      }}
      title={record.name}
    >
      {/* 항아리 이미지 */}
      <div style={{ position: 'relative', width: '64px', height: '78px' }}>
        <img
          src={jarImg}
          alt={record.name}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'contain',
            imageRendering: 'auto',
          }}
        />
        {/* 선택 표시 링 */}
        {isSelected && (
          <div
            style={{
              position: 'absolute',
              inset: '-4px',
              borderRadius: '50% 50% 40% 40%',
              border: '2px solid #C4956A',
              pointerEvents: 'none',
            }}
          />
        )}

      </div>

      {/* 항아리 라벨 */}
      <div
        style={{
          position: 'absolute',
          top: '80%',
          marginTop: '0px',
          zIndex: 10,
          background: isSelected
            ? 'linear-gradient(135deg, #C4956A, #a07040)'
            : 'rgba(255,250,240,0.92)',
          border: isSelected ? '1px solid #C4956A' : '1px solid #e8d5b8',
          borderRadius: '4px',
          padding: '2px 6px',
          fontSize: '10px',
          fontWeight: 600,
          color: isSelected ? '#fff' : '#5c3d1e',
          maxWidth: '72px',
          textAlign: 'center',
          whiteSpace: 'nowrap',
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
          letterSpacing: '-0.02em',
          transition: 'all 0.2s ease',
        }}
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
  const [hovered, setHovered] = React.useState(false);

  return (
    <div
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        position: 'relative',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        cursor: 'pointer',
        transition: 'transform 0.2s ease',
        transform: hovered ? 'translateY(-4px)' : 'translateY(0)',
      }}
      title="새 양조 일지 추가"
    >
      {/* 점선 항아리 SVG */}
      <svg
        width="64"
        height="78"
        viewBox="0 0 64 78"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ transition: 'all 0.2s ease' }}
      >
        {/* 항아리 몸체 (점선) - 전통 항아리 형태 */}
        <path
          d="M18 14 C14 14 10 16 9 22 C7 32 6 42 6 50 C6 62 14 74 32 74 C50 74 58 62 58 50 C58 42 57 32 55 22 C54 16 50 14 46 14 Z"
          stroke={hovered ? '#C4956A' : '#b89a78'}
          strokeWidth="1.5"
          strokeDasharray="5 3"
          fill={hovered ? 'rgba(196,149,106,0.08)' : 'rgba(184,154,120,0.05)'}
          strokeLinejoin="round"
        />
        {/* 항아리 목 */}
        <path
          d="M20 14 C20 10 22 6 26 5 L38 5 C42 6 44 10 44 14"
          stroke={hovered ? '#C4956A' : '#b89a78'}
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
          stroke={hovered ? '#C4956A' : '#b89a78'}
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
          stroke={hovered ? '#C4956A' : '#b89a78'}
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        <line
          x1="24"
          y1="44"
          x2="40"
          y2="44"
          stroke={hovered ? '#C4956A' : '#b89a78'}
          strokeWidth="1.8"
          strokeLinecap="round"
        />
      </svg>

      <div
        style={{
          position: 'absolute',
          top: '100%',
          marginTop: '6px',
          fontSize: '10px',
          fontWeight: 600,
          color: hovered ? '#C4956A' : '#b89a78',
          transition: 'color 0.2s ease',
          letterSpacing: '-0.01em',
        }}
      >
        새 양조 추가
      </div>
    </div>
  );
};

export default JarItem;

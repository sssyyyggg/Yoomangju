import React, { useRef, useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

export interface SimilarLiquor {
  id: string;
  name: string;
  similarity: number;
  keyword: string;
  reason?: string;
}

interface SimilarLiquorMindMapProps {
  currentLiquorName: string;
  similarLiquors: SimilarLiquor[];
  onNodeClick?: (liquor: SimilarLiquor) => void;
}

// ── 원형 유사도 게이지 ──────────────────────────────────────────
const SimilarityRing: React.FC<{ value: number; delay: number }> = ({ value, delay }) => {
  const radius = 14;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (value / 100) * circumference;
  const color = value >= 80 ? '#b07d4a' : value >= 65 ? '#c4a46a' : '#d4b88a';

  return (
    <div style={{ position: 'relative', width: '38px', height: '38px', flexShrink: 0 }}>
      <svg width="38" height="38" style={{ transform: 'rotate(-90deg)' }}>
        <circle cx="19" cy="19" r={radius} fill="none" stroke="#f0e4d0" strokeWidth="3" />
        <motion.circle
          cx="19" cy="19" r={radius}
          fill="none"
          stroke={color}
          strokeWidth="3"
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: offset }}
          transition={{ duration: 1.2, delay, ease: 'easeOut' }}
        />
      </svg>
      <div style={{
        position: 'absolute', inset: 0,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: '9px', fontWeight: 700, color, lineHeight: 1,
      }}>
        {value}%
      </div>
    </div>
  );
};

// ── 애니메이션 SVG 연결선 ────────────────────────────────────────
const AnimatedPath: React.FC<{ d: string; delay: number }> = ({ d, delay }) => (
  <motion.path
    d={d}
    stroke="url(#lineGradient)"
    strokeWidth="1.5"
    fill="none"
    strokeLinecap="round"
    strokeDasharray="6 4"
    initial={{ pathLength: 0, opacity: 0 }}
    animate={{ pathLength: 1, opacity: 1 }}
    transition={{ duration: 0.9, delay, ease: 'easeInOut' }}
    style={{ filter: 'drop-shadow(0 0 2px rgba(196, 149, 106, 0.25))' }}
  />
);

// ── 메인 컴포넌트 ────────────────────────────────────────────────
const SimilarLiquorMindMap: React.FC<SimilarLiquorMindMapProps> = ({
  currentLiquorName,
  similarLiquors,
  onNodeClick,
}) => {
  const leftNodeRef = useRef<HTMLDivElement>(null);
  const rightNodesRef = useRef<Array<HTMLDivElement | null>>([]);
  const svgContainerRef = useRef<HTMLDivElement>(null);
  const [linePaths, setLinePaths] = useState<string[]>([]);
  const [svgSize, setSvgSize] = useState({ w: 0, h: 0 });

  useEffect(() => {
    const updateLines = () => {
      if (!svgContainerRef.current || !leftNodeRef.current) return;
      if (rightNodesRef.current.filter(Boolean).length === 0) return;

      const svgRect = svgContainerRef.current.getBoundingClientRect();
      const leftRect = leftNodeRef.current.getBoundingClientRect();

      setSvgSize({ w: svgRect.width, h: svgRect.height });

      const startX = 0;
      const startY = leftRect.top - svgRect.top + leftRect.height / 2;
      const cx = svgRect.width * 0.5;

      const paths = rightNodesRef.current
        .filter((n): n is HTMLDivElement => n !== null)
        .map((node) => {
          const r = node.getBoundingClientRect();
          const endX = svgRect.width;
          const endY = r.top - svgRect.top + r.height / 2;
          return `M ${startX} ${startY} C ${cx} ${startY}, ${cx} ${endY}, ${endX} ${endY}`;
        });

      setLinePaths(paths);
    };

    updateLines();
    const t1 = setTimeout(updateLines, 50);
    const t2 = setTimeout(updateLines, 200);
    window.addEventListener('resize', updateLines);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      window.removeEventListener('resize', updateLines);
    };
  }, [similarLiquors, currentLiquorName]);

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45 }}
      style={{
        background: 'linear-gradient(145deg, #fffdf7 0%, #fdf6ed 100%)',
        border: '1px solid rgba(196, 149, 106, 0.25)',
        borderRadius: '16px',
        padding: '22px 24px',
        display: 'flex',
        flexDirection: 'column',
        gap: '20px',
        boxShadow: '0 4px 24px rgba(140, 90, 40, 0.06), inset 0 1px 0 rgba(255,255,255,0.8)',
        position: 'relative',
        overflow: 'hidden',
        flexShrink: 0,
      }}
    >
      {/* 배경 데코레이션 */}
      <div style={{
        position: 'absolute', top: '-60px', right: '-60px',
        width: '200px', height: '200px',
        background: 'radial-gradient(circle, rgba(196, 149, 106, 0.07) 0%, transparent 70%)',
        pointerEvents: 'none',
      }} />

      {/* 헤더 */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        <motion.span
          animate={{ rotate: [0, 10, -10, 0] }}
          transition={{ duration: 2.5, repeat: Infinity, repeatDelay: 4 }}
          style={{ fontSize: '16px', display: 'inline-block' }}
        >
          🔗
        </motion.span>
        <span style={{ fontSize: '14px', fontWeight: 700, color: '#5c3d1e', letterSpacing: '-0.2px' }}>
          유사 전통주
        </span>
        <motion.div
          animate={{ opacity: [1, 0.65, 1] }}
          transition={{ duration: 2.2, repeat: Infinity, ease: 'easeInOut' }}
          style={{
            marginLeft: 'auto',
            background: 'linear-gradient(135deg, rgba(196,149,106,0.12), rgba(176,130,87,0.12))',
            border: '1px solid rgba(196, 149, 106, 0.3)',
            padding: '4px 10px',
            borderRadius: '20px',
            display: 'flex',
            alignItems: 'center',
            gap: '5px',
          }}
        >
          <span style={{ fontSize: '8px', color: '#c4956a' }}>✦</span>
          <span style={{ fontSize: '11px', color: '#9a7050', fontWeight: 600, letterSpacing: '0.2px' }}>
            AI 기반 추천
          </span>
        </motion.div>
      </div>

      {/* 마인드맵 바디 */}
      <div style={{ display: 'flex', alignItems: 'stretch', minHeight: '160px', position: 'relative' }}>

        {/* 왼쪽: 현재 술 노드 */}
        <div style={{ flex: '0 0 auto', display: 'flex', alignItems: 'center', zIndex: 1 }}>
          <motion.div
            ref={leftNodeRef}
            initial={{ scale: 0.75, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.4, delay: 0.05, type: 'spring', stiffness: 220 }}
            style={{
              padding: '13px 18px',
              background: 'linear-gradient(135deg, #c4956a 0%, #a0723a 100%)',
              color: 'white',
              borderRadius: '14px',
              fontWeight: 800,
              fontSize: '14px',
              boxShadow: '0 6px 20px rgba(160, 114, 58, 0.35), 0 2px 6px rgba(160, 114, 58, 0.2)',
              border: '1px solid rgba(255,255,255,0.15)',
              position: 'relative',
              letterSpacing: '-0.3px',
              cursor: 'default',
            }}
          >
            {currentLiquorName}
            {/* 광택 오버레이 */}
            <div style={{
              position: 'absolute', inset: 0, borderRadius: '14px',
              background: 'linear-gradient(135deg, rgba(255,255,255,0.15) 0%, transparent 60%)',
              pointerEvents: 'none',
            }} />
            {/* 연결 점 */}
            <div style={{
              position: 'absolute', right: '-5px', top: '50%', transform: 'translateY(-50%)',
              width: '10px', height: '10px',
              background: 'linear-gradient(135deg, #e0c8b0, #c4956a)',
              borderRadius: '50%',
              border: '2px solid #fff',
              boxShadow: '0 0 0 3px rgba(196,149,106,0.18)',
            }} />
          </motion.div>
        </div>

        {/* 가운데: SVG 캔버스 */}
        <div
          ref={svgContainerRef}
          style={{ flex: '1 1 auto', position: 'relative', minWidth: '40px' }}
        >
          <svg
            width={svgSize.w || '100%'}
            height={svgSize.h || '100%'}
            style={{ position: 'absolute', top: 0, left: 0, overflow: 'visible', pointerEvents: 'none' }}
          >
            <defs>
              <linearGradient id="lineGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#c4956a" stopOpacity="0.55" />
                <stop offset="100%" stopColor="#c4956a" stopOpacity="0.18" />
              </linearGradient>
            </defs>
            <AnimatePresence>
              {linePaths.map((path, i) => (
                <AnimatedPath key={i} d={path} delay={0.3 + i * 0.1} />
              ))}
            </AnimatePresence>
          </svg>
        </div>

        {/* 오른쪽: 추천 카드 목록 */}
        <div style={{ flex: '0 0 auto', display: 'flex', flexDirection: 'column', gap: '10px', justifyContent: 'center', zIndex: 1 }}>
          {similarLiquors.map((liquor, index) => (
            <motion.div
              key={liquor.id}
              ref={el => { rightNodesRef.current[index] = el; }}
              initial={{ x: 18, opacity: 0 }}
              animate={{ x: 0, opacity: 1 }}
              transition={{ duration: 0.4, delay: 0.2 + index * 0.1, ease: 'easeOut' }}
              whileHover={onNodeClick ? {
                y: -2,
                scale: 1.01,
                boxShadow: '0 8px 24px rgba(160, 114, 58, 0.16)',
                transition: { duration: 0.18 },
              } : {}}
              onClick={() => onNodeClick?.(liquor)}
              style={{
                padding: '11px 16px',
                background: 'rgba(255, 253, 247, 0.92)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(196, 149, 106, 0.2)',
                borderRadius: '13px',
                boxShadow: '0 2px 10px rgba(100, 60, 20, 0.04), inset 0 1px 0 rgba(255,255,255,0.75)',
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                cursor: onNodeClick ? 'pointer' : 'default',
                position: 'relative',
                minWidth: '200px',
              }}
            >
              {/* 연결 점 */}
              <div style={{
                position: 'absolute', left: '-5px', top: '50%', transform: 'translateY(-50%)',
                width: '10px', height: '10px',
                background: 'linear-gradient(135deg, #e0c8b0, #c4956a)',
                borderRadius: '50%',
                border: '2px solid #fff',
                boxShadow: '0 0 0 3px rgba(196,149,106,0.15)',
              }} />

              <SimilarityRing value={liquor.similarity} delay={0.5 + index * 0.12} />

              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', flex: 1 }}>
                <span style={{ fontSize: '14px', fontWeight: 700, color: '#3a2010', letterSpacing: '-0.2px' }}>
                  {liquor.name}
                </span>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', alignItems: 'center' }}>
                  <span style={{
                    background: 'rgba(196, 149, 106, 0.1)',
                    border: '1px solid rgba(196, 149, 106, 0.22)',
                    borderRadius: '4px',
                    padding: '1px 6px',
                    fontWeight: 600,
                    color: '#7a5a35',
                    fontSize: '10px',
                  }}>
                    {liquor.keyword}
                  </span>
                  {liquor.reason && (
                    <span style={{ fontSize: '10px', color: '#9a7a55', opacity: 0.8 }}>
                      · {liquor.reason}
                    </span>
                  )}
                </div>
              </div>
            </motion.div>
          ))}
        </div>

      </div>
    </motion.div>
  );
};

export default SimilarLiquorMindMap;

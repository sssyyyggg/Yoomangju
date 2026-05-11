import React from 'react';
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
    <div className="relative w-[38px] h-[38px] shrink-0">
      <svg width="38" height="38" className="-rotate-90">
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
      <div className="absolute inset-0 flex items-center justify-center text-[9px] font-bold leading-none" style={{ color }}>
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
  const leftNodeRef = React.useRef<HTMLDivElement>(null);
  const rightNodesRef = React.useRef<Array<HTMLDivElement | null>>([]);
  const svgContainerRef = React.useRef<HTMLDivElement>(null);
  const [linePaths, setLinePaths] = React.useState<string[]>([]);
  const [svgSize, setSvgSize] = React.useState({ w: 0, h: 0 });

  React.useEffect(() => {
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
      className="relative flex flex-col gap-5 rounded-2xl py-[22px] px-6 overflow-hidden shrink-0 border border-[rgba(196,149,106,0.25)]"
      style={{
        background: 'linear-gradient(145deg, #fffdf7 0%, #fdf6ed 100%)',
        boxShadow: '0 4px 24px rgba(140, 90, 40, 0.06), inset 0 1px 0 rgba(255,255,255,0.8)',
      }}
    >
      {/* 배경 데코레이션 */}
      <div className="absolute -top-[60px] -right-[60px] w-[200px] h-[200px] pointer-events-none"
        style={{ background: 'radial-gradient(circle, rgba(196, 149, 106, 0.07) 0%, transparent 70%)' }}
      />

      {/* 헤더 */}
      <div className="flex items-center gap-2">
        <motion.span
          animate={{ rotate: [0, 10, -10, 0] }}
          transition={{ duration: 2.5, repeat: Infinity, repeatDelay: 4 }}
          className="text-[16px] inline-block"
        >
          🔗
        </motion.span>
        <span className="text-[14px] font-bold text-[#5c3d1e] tracking-[-0.2px]">
          유사 전통주
        </span>
        <motion.div
          animate={{ opacity: [1, 0.65, 1] }}
          transition={{ duration: 2.2, repeat: Infinity, ease: 'easeInOut' }}
          className="ml-auto flex items-center gap-[5px] border border-[rgba(196,149,106,0.3)] py-1 px-[10px] rounded-[20px]"
          style={{ background: 'linear-gradient(135deg, rgba(196,149,106,0.12), rgba(176,130,87,0.12))' }}
        >
          <span className="text-[8px] text-[#c4956a]">✦</span>
          <span className="text-[11px] text-[#9a7050] font-semibold tracking-[0.2px]">
            AI 기반 추천
          </span>
        </motion.div>
      </div>

      {/* 마인드맵 바디 */}
      <div className="flex items-stretch min-h-[160px] relative">

        {/* 왼쪽: 현재 술 노드 */}
        <div className="flex-[0_0_auto] flex items-center z-10">
          <motion.div
            ref={leftNodeRef}
            initial={{ scale: 0.75, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.4, delay: 0.05, type: 'spring', stiffness: 220 }}
            className="relative rounded-[14px] text-white font-[800] text-[14px] tracking-[-0.3px] cursor-default border border-[rgba(255,255,255,0.15)] py-[13px] px-[18px]"
            style={{
              background: 'linear-gradient(135deg, #c4956a 0%, #a0723a 100%)',
              boxShadow: '0 6px 20px rgba(160, 114, 58, 0.35), 0 2px 6px rgba(160, 114, 58, 0.2)',
            }}
          >
            {currentLiquorName}
            {/* 광택 오버레이 */}
            <div className="absolute inset-0 rounded-[14px] pointer-events-none"
              style={{ background: 'linear-gradient(135deg, rgba(255,255,255,0.15) 0%, transparent 60%)' }}
            />
            {/* 연결 점 */}
            <div className="absolute -right-[5px] top-1/2 -translate-y-1/2 w-[10px] h-[10px] rounded-full border-2 border-white"
              style={{
                background: 'linear-gradient(135deg, #e0c8b0, #c4956a)',
                boxShadow: '0 0 0 3px rgba(196,149,106,0.18)',
              }}
            />
          </motion.div>
        </div>

        {/* 가운데: SVG 캔버스 */}
        <div ref={svgContainerRef} className="flex-[1_1_auto] relative min-w-[40px]">
          <svg
            width={svgSize.w || '100%'}
            height={svgSize.h || '100%'}
            className="absolute top-0 left-0 overflow-visible pointer-events-none"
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
        <div className="flex-[0_0_auto] flex flex-col gap-[10px] justify-center z-10">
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
              className="relative flex items-center gap-3 rounded-[13px] py-[11px] px-4 border border-[rgba(196,149,106,0.2)] min-w-[200px]"
              style={{
                background: 'rgba(255, 253, 247, 0.92)',
                backdropFilter: 'blur(10px)',
                boxShadow: '0 2px 10px rgba(100, 60, 20, 0.04), inset 0 1px 0 rgba(255,255,255,0.75)',
                cursor: onNodeClick ? 'pointer' : 'default',
              }}
            >
              {/* 연결 점 */}
              <div className="absolute -left-[5px] top-1/2 -translate-y-1/2 w-[10px] h-[10px] rounded-full border-2 border-white"
                style={{
                  background: 'linear-gradient(135deg, #e0c8b0, #c4956a)',
                  boxShadow: '0 0 0 3px rgba(196,149,106,0.15)',
                }}
              />

              <SimilarityRing value={liquor.similarity} delay={0.5 + index * 0.12} />

              <div className="flex flex-col gap-1 flex-1">
                <span className="text-[14px] font-bold text-[#3a2010] tracking-[-0.2px]">
                  {liquor.name}
                </span>
                <div className="flex flex-wrap gap-1 items-center">
                  <span
                    className="text-[10px] font-semibold text-[#7a5a35] rounded px-[6px] py-[1px]"
                    style={{
                      background: 'rgba(196, 149, 106, 0.1)',
                      border: '1px solid rgba(196, 149, 106, 0.22)',
                    }}
                  >
                    {liquor.keyword}
                  </span>
                  {liquor.reason && (
                    <span className="text-[10px] text-[#9a7a55] opacity-80">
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

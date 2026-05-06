import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronDown } from 'lucide-react';
import type { RecipeClusterItem, RecipeListItem } from '../types';
import { useRecipes } from '../hooks';

// 공통 컴포넌트 임포트 (레이아웃용으로만 활용)
import Box from '@/shared/components/common/Box';

// ─────────────────────────────────────────────────────────────────────────────
// SimilarRecipeSection — 유사 전통주 추천 섹션 (군집 API 기반)
// GET /api/recipes/cluster/{recipe_id} 응답을 받아 전통주 느낌의 UI로 표시
// ─────────────────────────────────────────────────────────────────────────────

interface SimilarRecipeSectionProps {
  items: RecipeClusterItem[];
  isLoading?: boolean;
}

// 유사도(score) → 시각적 라벨 변환
function getScoreLabel(score: number): { label: string; color: string; bg: string } {
  if (score >= 0.95) return { label: '매우 유사', color: '#7a4010', bg: 'rgba(196,149,106,0.18)' };
  if (score >= 0.65) return { label: '유사',     color: '#6b5a3a', bg: 'rgba(196,149,106,0.12)' };
  return                     { label: '참고용',   color: '#9a8a70', bg: 'rgba(196,149,106,0.08)' };
}

// 점수 → 게이지 퍼센트
function scoreToPercent(score: number): number {
  return Math.round(Math.min(Math.max(score, 0), 1) * 100);
}

// ── 개별 카드 ──────────────────────────────────────────────────────────────

interface SimilarCardProps {
  item: RecipeClusterItem;
  index: number;
  allRecipes: RecipeListItem[];
}

const SimilarRecipeCard: React.FC<SimilarCardProps> = ({ item, index, allRecipes }) => {
  const navigate = useNavigate();
  const [hovered, setHovered] = useState(false);
  const { label: scoreLabel, color: scoreColor, bg: scoreBg } = getScoreLabel(item.score);
  const percent = scoreToPercent(item.score);

  // '물' 데이터 제외 처리
  const displayMissingItems = item.missing_items.filter((ing) => ing !== '물');

  const handleNavigate = () => {
    const targetRecipe = allRecipes.find((r) => r.mappingKey === item.recipe_id);
    if (targetRecipe) {
      navigate(`/recipes/${targetRecipe.recipeId}`);
      window.scrollTo(0, 0);
    } else {
      console.warn(`해당 mappingKey(${item.recipe_id})에 매칭되는 숫자 ID를 찾을 수 없습니다.`);
      navigate(`/recipes/${item.recipe_id}`);
      window.scrollTo(0, 0);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      style={{ width: '100%' }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <Box
        padding="large"
        radius="large"
        onClick={handleNavigate}
        htmlStyle={{
          display: 'flex',
          flexDirection: 'column',
          gap: '14px',
          background: hovered
            ? 'linear-gradient(145deg, #fffdf8, #fdf4e4)'
            : 'linear-gradient(145deg, #fffefb, #fdf8f0)',
          border: hovered ? '1.5px solid #d4a96a' : '1.5px solid #ecdccc',
          boxShadow: hovered
            ? '0 8px 28px rgba(139,115,85,0.2), 0 2px 8px rgba(196,149,106,0.15)'
            : '0 2px 12px rgba(139,115,85,0.08)',
          transform: hovered ? 'translateY(-4px)' : 'translateY(0)',
          transition: 'all 0.25s cubic-bezier(0.34, 1.56, 0.64, 1)',
          position: 'relative',
          overflow: 'hidden',
          cursor: 'pointer',
          textAlign: 'left',
        }}
      >
        <span
          style={{
            position: 'absolute',
            top: '-10px',
            right: '-10px',
            fontSize: '70px',
            opacity: 0.04,
            lineHeight: 1,
            pointerEvents: 'none',
            userSelect: 'none',
          }}
        >
          🍶
        </span>

        {/* 상단: 제목 + 점수 배지 */}
        <Box direction="row" justifyContent="space-between" alignItems="flex-start" gap="small">
          <h4 style={{ margin: 0, fontSize: '16px', fontWeight: 800, color: '#2a1505', letterSpacing: '-0.03em', lineHeight: 1.3, flex: 1 }}>
            {item.title}
          </h4>
          <span style={{ flexShrink: 0, fontSize: '11px', fontWeight: 700, color: scoreColor, background: scoreBg, border: `1px solid ${scoreColor}30`, borderRadius: '99px', padding: '3px 9px' }}>
            {scoreLabel}
          </span>
        </Box>

        {/* 유사도 게이지 바 */}
        <Box direction="column" gap="none">
          <Box direction="row" justifyContent="space-between" alignItems="center" htmlStyle={{ marginBottom: '5px' }}>
            <span style={{ fontSize: '11px', color: '#bba88a', fontWeight: 500 }}>요소 일치율</span>
            <span style={{ fontSize: '12px', fontWeight: 800, color: '#8a5a28' }}>{percent}%</span>
          </Box>
          <Box radius="circle" htmlStyle={{ height: '5px', background: 'rgba(196,149,106,0.15)', overflow: 'hidden' }}>
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${percent}%` }}
              transition={{ duration: 1, ease: "easeOut" }}
              style={{ height: '100%', background: 'linear-gradient(90deg, #d4a96a, #C4956A)', borderRadius: '99px' }}
            />
          </Box>
        </Box>

        {/* 공통 요소 */}
        {item.matched_items.length > 0 && (
          <Box direction="column" gap="small">
            <p style={{ margin: 0, fontSize: '11px', fontWeight: 700, color: '#5a8a50', textTransform: 'uppercase' }}>✓ 공통 요소</p>
            <Box direction="row" wrap gap="xsmall">
              {item.matched_items.slice(0, 4).map((ing) => (
                <Box key={ing} paddingHorizontal="small" radius="small" htmlStyle={{ fontSize: '11.5px', color: '#4a7a40', background: 'rgba(90,138,80,0.1)', border: '1px solid rgba(90,138,80,0.2)', padding: '2px 7px' }}>
                  {ing}
                </Box>
              ))}
            </Box>
          </Box>
        )}

        {/* 차별 요소 */}
        {displayMissingItems.length > 0 && (
          <Box direction="column" gap="small">
            <p style={{ margin: 0, fontSize: '11px', fontWeight: 700, color: '#C4956A', textTransform: 'uppercase' }}>✦ 이 술에만 있는 요소</p>
            <Box direction="row" wrap gap="xsmall">
              {displayMissingItems.slice(0, 3).map((ing) => (
                <Box key={ing} paddingHorizontal="small" radius="small" htmlStyle={{ fontSize: '11.5px', color: '#8a5a28', background: 'rgba(196,149,106,0.12)', border: '1px solid rgba(196,149,106,0.25)', padding: '2px 7px' }}>
                  {ing}
                </Box>
              ))}
            </Box>
          </Box>
        )}

        <Box direction="row" justifyContent="flex-end" htmlStyle={{ marginTop: '2px' }}>
          <span style={{ fontSize: '12px', color: '#C4956A', fontWeight: 700, opacity: hovered ? 1 : 0, transition: 'all 0.2s ease' }}>
            레시피 보기 →
          </span>
        </Box>
      </Box>
    </motion.div>
  );
};

// ── 스켈레톤 로딩 카드 ──────────────────────────────────────────────────────

const SkeletonCard: React.FC = () => (
  <Box padding="large" radius="large" htmlStyle={{ background: '#fdf8f0', border: '1.5px solid #ecdccc', gap: '14px' }}>
    {[60, 90, 40, 70].map((w, i) => (
      <div key={i} style={{ height: i === 0 ? '20px' : '12px', width: `${w}%`, background: 'linear-gradient(90deg, #f0e4d4 25%, #f9f0e4 50%, #f0e4d4 75%)', backgroundSize: '200% 100%', borderRadius: '6px', animation: 'shimmer 1.4s infinite' }} />
    ))}
  </Box>
);

// ── 메인 섹션 컴포넌트 ───────────────────────────────────────────────────────

const SimilarRecipeSection: React.FC<SimilarRecipeSectionProps> = ({ items, isLoading }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const { data: recipeResponse } = useRecipes();
  const allRecipes = recipeResponse?.data ?? [];

  if (!isLoading && items.length === 0) return null;

  return (
    <Box htmlStyle={{ width: '100%' }}>
      <style>{`
        @keyframes shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }
      `}</style>

      {/* 섹션 헤더 (클릭 시 토글) */}
      <Box
        onClick={() => setIsExpanded(!isExpanded)}
        direction="row"
        justifyContent="space-between"
        alignItems="center"
        paddingVertical="medium"
        htmlStyle={{
          borderBottom: '2px solid #f0e4d4',
          cursor: 'pointer',
          marginBottom: '24px',
        }}
      >
        <Box direction="row" alignItems="center" gap="medium">
          <Box
            alignItems="center"
            justifyContent="center"
            radius="medium"
            htmlStyle={{
              width: '40px',
              height: '40px',
              background: 'linear-gradient(135deg, #C4956A, #a07040)',
              fontSize: '20px',
              boxShadow: '0 4px 12px rgba(196,149,106,0.35)',
            }}
          >
            🍶
          </Box>
          <Box direction="column" gap="none">
            <h3 style={{ margin: 0, fontSize: '20px', fontWeight: 800, color: '#2a1505', letterSpacing: '-0.04em' }}>
              전통의 맥을 잇는 유사 술
            </h3>
            <p style={{ margin: '2px 0 0', fontSize: '13px', color: '#bba88a', fontWeight: 500 }}>
              AI가 재료 구성을 분석해 선별한 비슷한 전통주입니다
            </p>
          </Box>
        </Box>
        
        <motion.div
          animate={{ rotate: isExpanded ? 180 : 0 }}
          transition={{ duration: 0.3, ease: 'easeInOut' }}
          style={{ color: '#C4956A', display: 'flex', alignItems: 'center' }}
        >
          <ChevronDown size={28} />
        </motion.div>
      </Box>

      {/* 펼쳐지는 영역 */}
      <AnimatePresence initial={false}>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.4, ease: [0.04, 0.62, 0.23, 0.98] }}
            style={{ overflow: 'hidden' }}
          >
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))',
              gap: '16px',
              paddingBottom: '20px'
            }}>
              {isLoading
                ? Array.from({ length: 3 }).map((_, i) => <SkeletonCard key={i} />)
                : items.map((item, i) => (
                    <SimilarRecipeCard key={item.recipe_id} item={item} index={i} allRecipes={allRecipes} />
                  ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </Box>
  );
};

export default SimilarRecipeSection;

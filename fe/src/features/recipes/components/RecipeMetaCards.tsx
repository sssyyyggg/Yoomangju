import React from 'react';
import type { Recipe } from '../types';
import { Card } from '@/shared/components/common/Card';
import { Box } from '@/shared/components/common/Box';

// ─────────────────────────────────────────────────────────────────────────────
// RecipeMetaCards — 소요시간 / 난이도 / 계절 정보 카드 3개
// ─────────────────────────────────────────────────────────────────────────────

interface RecipeMetaCardsProps {
  recipe: Recipe;
}

const SPEED_LABEL: Record<string, string> = {
  빠름: '3~5일 소요',
  보통: '7~14일 소요',
  느림: '20일 이상 소요',
};

const SPEED_DIFFICULTY: Record<string, string> = {
  빠름: '초급',
  보통: '중급',
  느림: '고급',
};

interface MetaCardProps {
  icon: string;
  label: string;
  value: string;
}

const MetaCard: React.FC<MetaCardProps> = ({ icon, label, value }) => (
  <Card
    elevation="none"
    radius="large"
    background="white"
    htmlStyle={{
      flex: '1 1 0',
      minWidth: '120px',
      padding: '24px 16px',
      border: '1px solid #eee8df',
      boxShadow: '0 4px 12px rgba(139,115,85,0.06)',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
    }}
  >
    {/* 아이콘 */}
    <div style={{ fontSize: '26px', marginBottom: '10px' }}>{icon}</div>
    <div
      style={{
        height: '1px',
        background: '#f0e6d8',
        margin: '10px auto',
        width: '40px',
      }}
    />
    <p
      style={{
        margin: '0 0 2px',
        fontSize: '11px',
        color: '#bba88a',
        fontWeight: 500,
      }}
    >
      {label}
    </p>
    <p
      style={{
        margin: 0,
        fontSize: '15px',
        fontWeight: 800,
        color: '#2a1505',
        letterSpacing: '-0.02em',
        whiteSpace: 'nowrap',
      }}
    >
      {value}
    </p>
    </Card>
);

const RecipeMetaCards: React.FC<RecipeMetaCardsProps> = ({ recipe }) => {
  const speed = recipe.search_meta.facets.speed ?? recipe.search_meta.speed ?? '보통';
  const season = recipe.season ?? '-';

  return (
    <Box direction="row" wrap htmlStyle={{ gap: '20px' }}>
      <MetaCard icon="⏱️" label="소요시간" value={SPEED_LABEL[speed] ?? `${speed}`} />
      <MetaCard icon="🏆" label="난이도" value={SPEED_DIFFICULTY[speed] ?? '중급'} />
      <MetaCard icon="🌸" label="계절" value={season === '-' ? '-' : `${season}`} />
    </Box>
  );
};

export default RecipeMetaCards;

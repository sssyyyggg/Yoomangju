import React from 'react';
import type { Recipe } from '../types';
import { Badge } from '@/shared/components/common/Badge';
import { Box } from '@/shared/components/common/Box';
import { Paragraph } from '@/shared/components/common/Paragraph';

// ─────────────────────────────────────────────────────────────────────────────
// RecipeHeader — 레시피 상단 헤더 (제목, 카테고리 뱃지, 출처 카드)
// ─────────────────────────────────────────────────────────────────────────────

interface RecipeHeaderProps {
  recipe: Recipe;
}

const TYPE_BADGE_COLOR: Record<string, 'blue' | 'red' | 'grey' | 'green'> = {
  발효주: 'grey',
  증류주: 'blue',
  과하주: 'green',
  혼성주: 'red',
};

const RecipeHeader: React.FC<RecipeHeaderProps> = ({ recipe }) => {

  return (
    <Box direction="column">
      {/* 제목 */}
      <h1
        style={{
          margin: '0 0 4px',
          fontSize: 'clamp(26px, 4vw, 34px)',
          fontWeight: 800,
          color: '#1a0c00',
          letterSpacing: '-0.04em',
          lineHeight: 1.2,
          borderBottom: '3px solid #C4956A',
          display: 'inline-block',
          paddingBottom: '4px',
          width: 'fit-content',
        }}
      >
        {recipe.title}
      </h1>

      {/* 원제명 (한자 등) */}
      {recipe.detail_meta.original_title !== recipe.title && (
        <Paragraph
          typography="st11"
          color="#9a7a55"
          style={{ margin: '4px 0 0' }}
        >
          ({recipe.detail_meta.original_title})
        </Paragraph>
      )}

      {/* 카테고리 뱃지 */}
      <Box direction="row" wrap gap="small" htmlStyle={{ marginTop: '20px' }}>
        {recipe.search_meta.categories.map((cat) => {
          const color = TYPE_BADGE_COLOR[cat] ?? 'grey';
          return (
            <Badge key={cat} size="small" color={color} variant="fill">
              {cat}
            </Badge>
          );
        })}
      </Box>

      {/* 출처 문헌 카드 */}
      <Box
        direction="row"
        alignItems="center"
        gap="medium"
        background="white"
        radius="large"
        htmlStyle={{
          marginTop: '24px',
          padding: '14px 20px',
          boxShadow: '0 4px 15px rgba(139,115,85,0.08)',
          minWidth: '220px',
          width: 'fit-content',
        }}
      >
        {/* 문헌 아이콘 */}
        <Box
          alignItems="center"
          justifyContent="center"
          radius="small"
          htmlStyle={{
            width: '36px',
            height: '36px',
            background: 'linear-gradient(135deg, #fdf0e0, #f5e0c4)',
            fontSize: '18px',
            flexShrink: 0,
          }}
        >
          📜
        </Box>
        <Box direction="column">
          <Paragraph
            typography="st13"
            fontWeight="medium"
            color="#bba88a"
          >
            기록된 문헌
          </Paragraph>
          <Paragraph
            typography="st6"
            fontWeight="bold"
            color="#C4956A"
            style={{ marginTop: '2px', letterSpacing: '-0.02em' }}
          >
            {recipe.source_name}
          </Paragraph>
        </Box>
      </Box>
    </Box>
  );
};

export default RecipeHeader;

import React from 'react';
import type { Recipe } from '../types';
import { Badge } from '@/shared/components/common/Badge';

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
  const { facets } = recipe.search_meta;

  return (
    <div>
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
        }}
      >
        {recipe.title}
      </h1>

      {/* 원제명 (한자 등) */}
      {recipe.detail_meta.original_title !== recipe.title && (
        <p style={{ margin: '4px 0 0', fontSize: '13px', color: '#9a7a55' }}>
          ({recipe.detail_meta.original_title})
        </p>
      )}

      {/* 카테고리 뱃지 */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginTop: '20px' }}>
        {recipe.search_meta.categories.map((cat) => {
          const color = TYPE_BADGE_COLOR[cat] ?? 'grey';
          return (
            <Badge key={cat} size="small" color={color} variant="fill">
              {cat}
            </Badge>
          );
        })}
      </div>

      {/* 출처 문헌 카드 */}
      <div
        style={{
          marginTop: '24px',
          display: 'inline-flex',
          alignItems: 'center',
          gap: '12px',
          background: '#fff',
          border: '1px solid #e8ddd0',
          borderRadius: '12px',
          padding: '12px 18px',
          boxShadow: '0 2px 8px rgba(139,115,85,0.06)',
          minWidth: '200px',
        }}
      >
        {/* 문헌 아이콘 */}
        <div
          style={{
            width: '36px',
            height: '36px',
            borderRadius: '8px',
            background: 'linear-gradient(135deg, #fdf0e0, #f5e0c4)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '18px',
            flexShrink: 0,
          }}
        >
          📜
        </div>
        <div>
          <p style={{ margin: 0, fontSize: '11px', color: '#bba88a', fontWeight: 500 }}>
            기록된 문헌
          </p>
          <p
            style={{
              margin: '2px 0 0',
              fontSize: '15px',
              fontWeight: 700,
              color: '#C4956A',
              letterSpacing: '-0.02em',
            }}
          >
            {recipe.source_name}
          </p>
        </div>
      </div>
    </div>
  );
};

export default RecipeHeader;

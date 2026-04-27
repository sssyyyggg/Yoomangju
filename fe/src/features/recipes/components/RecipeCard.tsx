import React from 'react';
import type { Recipe } from '../types';
import { Badge } from '@/shared/components/common/Badge';

// ─────────────────────────────────────────────
// RecipeCard — 레시피 목록 카드
// 추후: onClick 으로 /recipes/:id 상세 페이지로 라우팅
// ─────────────────────────────────────────────

interface RecipeCardProps {
  recipe: Recipe;
  onClick?: (recipeId: string) => void;
}

const TYPE_BADGE_COLOR: Record<string, 'blue' | 'red' | 'grey' | 'green'> = {
  발효주: 'grey',
  증류주: 'blue',
  과하주: 'green',
  혼성주: 'red',
};

const RecipeCard: React.FC<RecipeCardProps> = ({ recipe, onClick }) => {
  const [hovered, setHovered] = React.useState(false);
  const { facets } = recipe.search_meta;
  const typeBadgeColor = TYPE_BADGE_COLOR[facets.category_type] ?? 'grey';

  return (
    <button
      type="button"
      onClick={() => onClick?.(recipe.recipe_id)}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        background: '#fff',
        border: '1px solid #f0ece4',
        borderRadius: '16px',
        padding: '18px 20px',
        display: 'flex',
        alignItems: 'center',
        gap: '16px',
        cursor: 'pointer',
        textAlign: 'left',
        width: '100%',
        transition: 'transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease',
        transform: hovered ? 'translateY(-3px)' : 'translateY(0)',
        boxShadow: hovered
          ? '0 8px 24px rgba(139,115,85,0.14)'
          : '0 2px 8px rgba(0,0,0,0.04)',
        borderColor: hovered ? '#ddd0be' : '#f0ece4',
      }}
    >
      {/* 술병 아이콘 */}
      <div
        style={{
          width: '48px',
          height: '48px',
          borderRadius: '12px',
          background: 'linear-gradient(135deg, #fdf0e0, #f5e0c4)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0,
          fontSize: '22px',
          color: '#C4956A',
          border: '1px solid rgba(196,149,106,0.2)',
        }}
      >
        🍶
      </div>

      {/* 텍스트 정보 */}
      <div style={{ flex: 1, minWidth: 0 }}>
        {/* 제목 */}
        <p
          style={{
            margin: '0 0 8px',
            fontSize: '15px',
            fontWeight: 700,
            color: '#2a1505',
            letterSpacing: '-0.03em',
            whiteSpace: 'nowrap',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
          }}
        >
          {recipe.title}
        </p>

        {/* 뱃지 + 출처 */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '5px', alignItems: 'center' }}>
          <Badge size="xsmall" color={typeBadgeColor} variant="fill">
            {facets.category_type}
          </Badge>
          <Badge size="xsmall" color="grey" variant="outline">
            {facets.category_mash}
          </Badge>
          <span
            style={{
              marginLeft: '2px',
              fontSize: '11px',
              color: '#bba88a',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
            }}
          >
            {recipe.source_name}
          </span>
        </div>
      </div>
    </button>
  );
};

export default RecipeCard;

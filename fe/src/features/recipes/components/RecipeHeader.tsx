import React from 'react';
import type { Recipe } from '../types';
import { Badge } from '@/shared/components/common/Badge';// ─────────────────────────────────────────────────────────────────────────────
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
    <div className="flex flex-col">
      {/* 제목 */}
      <h1 className="m-0 mb-1 text-[clamp(26px,4vw,34px)] font-extrabold text-[#1a0c00] tracking-[-0.04em] leading-[1.2] border-b-[3px] border-[#C4956A] inline-block pb-1 w-fit">
        {recipe.title}
      </h1>

      {/* 원제명 (한자 등) */}
      {recipe?.detail_meta?.original_title && recipe?.detail_meta?.original_title !== recipe.title && (
        <p className="mt-1 mb-0 text-[14px] text-[#9a7a55]">
          ({recipe.detail_meta.original_title})
        </p>
      )}

      {/* 카테고리 뱃지 */}
      <div className="flex flex-row flex-wrap gap-2 mt-5">
        {(recipe?.search_meta?.categories?.filter(cat => cat !== 'None') || [recipe.categoryType, recipe.categoryGrain, recipe.categoryMash].filter(cat => cat && cat !== 'None')).map((cat) => {
          const color = TYPE_BADGE_COLOR[cat as string] ?? 'grey';
          return (
            <Badge key={cat as string} size="small" color={color} variant="fill">
              {cat}
            </Badge>
          );
        })}
      </div>

      {/* 출처 문헌 카드 */}
      <div className="flex flex-row items-center gap-4 bg-white rounded-2xl mt-6 px-5 py-[14px] shadow-[0_4px_15px_rgba(139,115,85,0.08)] min-w-[220px] w-fit">
        {/* 문헌 아이콘 */}
        <div className="flex items-center justify-center rounded-lg w-9 h-9 bg-gradient-to-br from-[#fdf0e0] to-[#f5e0c4] text-[18px] shrink-0">
          📜
        </div>
        <div className="flex flex-col">
          <p className="text-[13px] font-medium text-[#bba88a] m-0">
            기록된 문헌
          </p>
          <p className="mt-[2px] mb-0 text-[16px] font-bold text-[#C4956A] tracking-[-0.02em]">
            {recipe?.literatureTitles && recipe.literatureTitles.length > 0 
              ? recipe.literatureTitles.join(', ') 
              : '출처 정보 없음'}
          </p>
        </div>
      </div>
    </div>
  );
};

export default RecipeHeader;

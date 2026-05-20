import React from 'react';
import type { RecipeListItem } from '../types';
import { Badge } from '@/shared/components/common/Badge';

import pureGrainWineImg from '@/assets/images/alcohol/pureGrainWine.webp';
import yakjuImg from '@/assets/images/alcohol/yakju.webp';
import jungtangjuImg from '@/assets/images/alcohol/jungtangju.webp';
import defaultImg from '@/assets/images/alcohol/default.webp';

// ─────────────────────────────────────────────
// RecipeCard — 레시피 목록 카드
// ─────────────────────────────────────────────

interface RecipeCardProps {
  recipe: RecipeListItem;
  onClick?: (recipeId: string) => void;
}

const TYPE_BADGE_COLOR: Record<string, 'blue' | 'red' | 'grey' | 'green'> = {
  발효주: 'grey',
  증류주: 'blue',
  과하주: 'green',
  혼성주: 'red',
};

/** categoryGrain 값에 따라 표시할 이미지를 반환 */
function getGrainImage(categoryGrain: string | null | undefined): string {
  switch (categoryGrain) {
    case '순곡주': return pureGrainWineImg;
    case '약용주': return yakjuImg;
    case '중탕주': return jungtangjuImg;
    default:       return defaultImg;
  }
}

const RecipeCard: React.FC<RecipeCardProps> = ({ recipe, onClick }) => {
  const typeBadgeColor = TYPE_BADGE_COLOR[recipe.categoryType] ?? 'grey';
  const grainImage = getGrainImage(recipe.categoryGrain);

  return (
    <button
      type="button"
      onClick={(e) => {
        e.preventDefault();
        e.stopPropagation();
        onClick?.(recipe.recipeId.toString());
      }}
      className="flex items-center gap-4 w-full p-[18px_20px] !bg-[#ffffff] border border-[#f0ece4] rounded-2xl text-left cursor-pointer transition-[box-shadow,border-color,transform] duration-[150ms] ease-out shadow-[0_2px_8px_rgba(0,0,0,0.04)] hover:shadow-[0_6px_20px_rgba(139,115,85,0.12)] hover:border-[#ddd0be] active:scale-[0.98]"
    >
      {/* categoryGrain 기반 술 이미지 */}
      <div
        className="flex items-center justify-center shrink-0 w-12 h-12 rounded-xl overflow-hidden border border-[rgba(196,149,106,0.2)] bg-gradient-to-br from-[#fdf0e0] to-[#f5e0c4]"
      >
        <img
          src={grainImage}
          alt={recipe.categoryGrain ?? '전통주'}
          className="w-full h-full object-cover"
        />
      </div>

      {/* 텍스트 정보 */}
      <div className="flex-1 min-w-0">
        <div className="flex flex-col gap-0.5 mb-2.5 min-w-0">
          <p className="m-0 text-[17px] font-extrabold text-[#2a1505] tracking-[-0.02em] whitespace-nowrap overflow-hidden text-ellipsis">
            {recipe.title}
          </p>
          {recipe.literatureTitles && recipe.literatureTitles.length > 0 && (
            <span className="text-[12px] font-medium text-[#9a7a55] opacity-80 whitespace-nowrap overflow-hidden text-ellipsis">
              {recipe.literatureTitles
                .map((lit: any) => (typeof lit === 'object' ? (lit.title || lit.name || '') : lit))
                .filter(Boolean)
                .join(', ')}
            </span>
          )}
        </div>

        {/* 뱃지 + 시즌 */}
        <div className="flex flex-wrap items-center gap-[5px]">
          {recipe.categoryType && recipe.categoryType !== 'None' && (
            <Badge size="xsmall" color={typeBadgeColor} variant="fill">
              {recipe.categoryType}
            </Badge>
          )}
          {recipe.categoryMash && recipe.categoryMash !== 'None' && (
            <Badge size="xsmall" color="grey" variant="outline">
              {recipe.categoryMash}
            </Badge>
          )}
          {recipe.season && recipe.season !== 'None' && (
            <span className="ml-[2px] text-[11px] text-[#bba88a] overflow-hidden text-ellipsis whitespace-nowrap">
              {recipe.season}
            </span>
          )}
        </div>
      </div>
    </button>
  );
};

export default RecipeCard;

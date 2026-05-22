import React, { useState } from 'react';
import { X } from 'lucide-react';
import type { Literature, RecipeDetail } from '../types';
import { Badge } from '@/shared/components/common/Badge';

interface RecipeHeaderProps {
  recipe: RecipeDetail;
}

const TYPE_BADGE_COLOR: Record<string, 'blue' | 'red' | 'grey' | 'green'> = {
  발효주: 'grey',
  증류주: 'blue',
  과하주: 'green',
  혼성주: 'red',
};

const RecipeHeader: React.FC<RecipeHeaderProps> = ({ recipe }) => {
  const [selectedLiterature, setSelectedLiterature] = useState<Literature | null>(null);
  const literatures = recipe.literatures ?? [];

  return (
    <div className="flex flex-col">
      <h1 className="m-0 mb-1 inline-block w-fit border-b-[3px] border-[#C4956A] pb-1 text-[clamp(26px,4vw,34px)] font-extrabold leading-[1.2] tracking-[-0.04em] text-[#1a0c00]">
        {recipe.title}
      </h1>

      <div className="mt-5 flex flex-row flex-wrap gap-2">
        {[recipe.categoryType, recipe.categoryGrain, recipe.categoryMash]
          .filter((cat) => cat && cat !== 'None')
          .map((cat) => {
            const color = TYPE_BADGE_COLOR[cat] ?? 'grey';
            return (
              <Badge key={cat} size="small" color={color} variant="fill">
                {cat}
              </Badge>
            );
          })}
      </div>

      <div className="relative mt-6 flex w-fit min-w-[220px] flex-row items-center gap-4 rounded-2xl bg-white px-5 py-[14px] shadow-[0_4px_15px_rgba(139,115,85,0.08)]">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-[#fdf0e0] to-[#f5e0c4] text-[18px]">
          📜
        </div>
        <div className="flex flex-col">
          <p className="m-0 text-[13px] font-medium text-[#bba88a]">기록 문헌</p>
          <p className="mb-0 mt-[2px] text-[16px] font-bold tracking-[-0.02em] text-[#C4956A]">
            {literatures.length > 0
              ? literatures.map((literature, index) => (
                  <React.Fragment key={literature.id}>
                    {index > 0 ? <span className="mx-1 text-[#ddc3a0]">,</span> : null}
                    <button
                      type="button"
                      onClick={() => setSelectedLiterature(literature)}
                      className="cursor-pointer border-0 bg-transparent p-0 text-[16px] font-bold text-[#C4956A] underline decoration-[#e5c7a6] decoration-dotted underline-offset-4 transition hover:text-[#8f6031]"
                    >
                      {literature.title}
                    </button>
                  </React.Fragment>
                ))
              : '문헌 정보 없음'}
          </p>
        </div>

        {selectedLiterature && (
          <div className="absolute left-0 top-[calc(100%+12px)] z-30 w-[min(520px,calc(100vw-48px))] rounded-2xl border border-[#eadbc9] bg-white px-5 py-4 shadow-[0_12px_32px_rgba(139,115,85,0.18)]">
            <div className="flex items-start justify-between gap-4">
              <div className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1">
                <strong className="text-[16px] font-extrabold text-[#2a1505]">
                  {selectedLiterature.title}
                </strong>
                <span className="text-[13px] font-semibold text-[#8b7355]">
                  {selectedLiterature.author || '저자 미상'}
                </span>
                <span className="rounded-full bg-[#f8efe5] px-2 py-0.5 text-[12px] font-bold text-[#a8784c]">
                  {selectedLiterature.writeAt ? `${selectedLiterature.writeAt}년` : '연도 미상'}
                </span>
              </div>
              <button
                type="button"
                onClick={() => setSelectedLiterature(null)}
                aria-label="문헌 정보 닫기"
                className="grid size-8 shrink-0 place-items-center rounded-full text-[#9a7a60] transition hover:bg-[#f5efe7] hover:text-[#5a3a1a]"
              >
                <X size={16} />
              </button>
            </div>
            <p className="mb-0 mt-3 rounded-xl bg-[#fffaf4] px-4 py-3 text-[14px] leading-[1.75] text-[#5a3a1a]">
              {selectedLiterature.memo || '등록된 문헌 메모가 없습니다.'}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default RecipeHeader;

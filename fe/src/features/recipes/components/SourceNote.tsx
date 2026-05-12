import React from 'react';
import type { RecipeDetail } from '../types';
import { Box } from '@/shared/components/common/Box';

// ─────────────────────────────────────────────────────────────────────────────
// SourceNote — 출처 문헌 안내 박스 (하단)
// ─────────────────────────────────────────────────────────────────────────────

interface SourceNoteProps {
  recipe: RecipeDetail;
}

const SourceNote: React.FC<SourceNoteProps> = ({ recipe }) => {
  const sourceName = recipe?.literatureTitles?.length > 0
    ? recipe.literatureTitles
        .map((lit: any) => (typeof lit === 'object' ? (lit.title || lit.name || '') : lit))
        .filter(Boolean)
        .join(', ')
    : '알 수 없음';

  return (
    <Box
      background="transparent"
      radius="large"
      htmlStyle={{
        padding: '18px 22px',
        marginTop: '24px',
        background: 'rgba(139, 115, 85, 0.06)',
        border: '1px solid #e8ddd0',
      }}
    >
      <p className="m-0 mb-[6px] text-[14px] font-bold text-[#7a5a30]">
        📖 출처 문헌 안내
      </p>
      <p className="m-0 mb-1 text-[14px] text-[#5a3a1a] leading-[1.7]">
        이 술은 『{sourceName}』에 기록된 전통 양조법입니다.
      </p>
    </Box>
  );
};

export default SourceNote;

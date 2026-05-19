import React from 'react';
import type { RecipeDetail } from '../types';
import { Box } from '@/shared/components/common/Box';

interface SourceNoteProps {
  recipe: RecipeDetail;
}

const SourceNote: React.FC<SourceNoteProps> = ({ recipe }) => {
  const sourceName =
    recipe.literatures?.length > 0
      ? recipe.literatures
          .map((literature) => literature.title)
          .filter(Boolean)
          .join(', ')
      : '문헌 정보 없음';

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
        원문 문헌 정보
      </p>
      <p className="m-0 mb-1 text-[14px] leading-[1.7] text-[#5a3a1a]">
        이 레시피는 {sourceName} 문헌을 기반으로 정리되었습니다.
      </p>
    </Box>
  );
};

export default SourceNote;

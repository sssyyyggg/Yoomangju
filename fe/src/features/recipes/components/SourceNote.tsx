import React from 'react';
import type { Recipe } from '../types';
import { Box } from '@/shared/components/common/Box';

// ─────────────────────────────────────────────────────────────────────────────
// SourceNote — 출처 문헌 안내 박스 (하단)
// ─────────────────────────────────────────────────────────────────────────────

interface SourceNoteProps {
  recipe: Recipe;
}

const SourceNote: React.FC<SourceNoteProps> = ({ recipe }) => {
  const sourceName = recipe.detail_meta.original_source || recipe.source_name;
  const indexText = recipe.raw_text.index_text;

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
      <p
        style={{
          margin: '0 0 6px',
          fontSize: '14px',
          fontWeight: 700,
          color: '#7a5a30',
        }}
      >
        📖 출처 문헌 안내
      </p>
      <p
        style={{
          margin: '0 0 4px',
          fontSize: '14px',
          color: '#5a3a1a',
          lineHeight: 1.7,
        }}
      >
        이 술은 『{sourceName}』에 기록된 전통 양조법입니다.
      </p>
      {indexText && (
        <p
          style={{
            margin: '6px 0 0',
            fontSize: '13px',
            color: '#8a6a4a',
            lineHeight: 1.6,
            whiteSpace: 'pre-line',
          }}
        >
          {indexText}
        </p>
      )}
    </Box>
  );
};

export default SourceNote;

import React from 'react';
import type { RecipeDetail } from '../types';
import { Card } from '@/shared/components/common/Card';

// ─────────────────────────────────────────────────────────────────────────────
// ProcessSteps — 만드는 법 (마침표 기준 스텝 분리 출력)
// ─────────────────────────────────────────────────────────────────────────────

interface ProcessStepsProps {
  recipe: RecipeDetail;
}

const ProcessSteps: React.FC<ProcessStepsProps> = ({ recipe }) => {
  const content = recipe?.trsText;

  if (!content) return null;

  // 마침표 기준으로 문장 분리 후, 빈 문자열 제거
  const steps = content
    .split('. ')
    .map((s) => s.trim())
    .filter((s) => s.length > 0);

  return (
    <div className="mb-[60px]">
      {/* 섹션 제목 */}
      <h2 className="m-0 mb-6 text-[24px] font-[800] text-[#1a0c00] tracking-[-0.04em] flex items-center gap-[10px]">
        <span>👨‍🍳</span> 만드는 법
      </h2>

      {/* 스텝 목록 */}
      <Card
        elevation="none"
        radius="large"
        background="white"
        htmlStyle={{
          padding: '32px',
          border: '1px solid #eee8df',
          boxShadow: '0 2px 12px rgba(139,115,85,0.06)',
        }}
      >
        <ol className="m-0 p-0 list-none">
          {steps.map((step, idx) => (
            <li
              key={idx}
              className={`flex items-start gap-4 py-[14px] ${idx < steps.length - 1 ? 'border-b border-[#f5f0ea]' : 'border-none'}`}
            >
              {/* 번호 뱃지 */}
              <div
                className="min-w-[28px] h-[28px] rounded-full text-white flex items-center justify-center text-[12px] font-[800] shrink-0 mt-[2px] shadow-[0_2px_6px_rgba(196,149,106,0.35)]"
                style={{ background: 'linear-gradient(135deg, #C4956A, #a07040)' }}
              >
                {idx + 1}
              </div>

              {/* 문장 */}
              <p className="m-0 text-[15px] text-[#3a2010] leading-[1.8] font-normal">
                {step}
              </p>
            </li>
          ))}
        </ol>
      </Card>
    </div>
  );
};

export default ProcessSteps;


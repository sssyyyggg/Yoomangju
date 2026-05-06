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
    <div style={{ marginBottom: '60px' }}>
      {/* 섹션 제목 */}
      <h2
        style={{
          margin: '0 0 24px',
          fontSize: '24px',
          fontWeight: 800,
          color: '#1a0c00',
          letterSpacing: '-0.04em',
          display: 'flex',
          alignItems: 'center',
          gap: '10px',
        }}
      >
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
        <ol style={{ margin: 0, padding: 0, listStyle: 'none' }}>
          {steps.map((step, idx) => (
            <li
              key={idx}
              style={{
                display: 'flex',
                alignItems: 'flex-start',
                gap: '16px',
                padding: '14px 0',
                borderBottom: idx < steps.length - 1 ? '1px solid #f5f0ea' : 'none',
              }}
            >
              {/* 번호 뱃지 */}
              <div
                style={{
                  minWidth: '28px',
                  height: '28px',
                  borderRadius: '50%',
                  background: 'linear-gradient(135deg, #C4956A, #a07040)',
                  color: '#fff',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: '12px',
                  fontWeight: 800,
                  flexShrink: 0,
                  marginTop: '2px',
                  boxShadow: '0 2px 6px rgba(196,149,106,0.35)',
                }}
              >
                {idx + 1}
              </div>

              {/* 문장 */}
              <p
                style={{
                  margin: 0,
                  fontSize: '15px',
                  color: '#3a2010',
                  lineHeight: 1.8,
                  fontWeight: 400,
                }}
              >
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


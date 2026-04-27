import React from 'react';
import type { Recipe, RecipeStep } from '../types';
import { Card } from '@/shared/components/common/Card';
import { Box } from '@/shared/components/common/Box';

// ─────────────────────────────────────────────────────────────────────────────
// ProcessSteps — 만든 법 (단계별 양조 과정)
// ─────────────────────────────────────────────────────────────────────────────

interface ProcessStepsProps {
  recipe: Recipe;
}

const STAGE_COLOR: Record<string, string> = {
  밑술: '#C4956A',
  덧술: '#7a5a30',
  증류: '#4a7ab5',
  단양: '#5a9a5a',
};

// 액션명에 대한 한국어 유사어/연관어 맵핑 (추론 정확도 향상)
const ACTION_KEYWORDS: Record<string, string[]> = {
  혼합: ['섞어', '비벼', '합쳐', '버무려', '넣어'],
  죽쑤기: ['죽을', '죽쑤기', '끓여'],
  증자: ['찌기', '찐', '찝니다', '고두밥'],
  탕혼: ['뜨거운 물', '식힌', '식히기'],
  침출: ['담가', '불린', '하룻밤'],
};

function formatAmount(amount: number, unit: string): string {
  if (unit === 'ml') return amount >= 1000 ? `${amount / 1000}L` : `${amount}ml`;
  if (unit === 'g') return amount >= 1000 ? `${amount / 1000}kg` : `${amount}g`;
  return `${amount}${unit}`;
}

/**
 * process 배열을 사용하여 문장을 생성하는 폴백 로직
 */
function buildStepsFromProcess(process: RecipeStep[]): Array<{ no: number; stage: string; text: string }> {
  const steps: Array<{ no: number; stage: string; text: string }> = [];
  let globalNo = 1;

  for (const step of process) {
    const { stage, actions, ingredients } = step;

    if (ingredients.length > 0) {
      const ingList = ingredients
        .map((ing) => `${ing.name} ${formatAmount(ing.amount, ing.unit)}`)
        .join(', ');
      steps.push({
        no: globalNo++,
        stage,
        text: `${ingList}을(를) 준비합니다.`,
      });
    }

    if (actions.length > 0) {
      const actionText = actions.join(', ');
      steps.push({
        no: globalNo++,
        stage,
        text: `${actionText} 과정을 진행합니다.`,
      });
    }
  }
  return steps;
}

/**
 * 텍스트 기반으로 단계를 파싱하고 process 메타데이터를 참조하여 스테이지를 정교하게 추론함
 */
function parseBrewingSteps(recipe: Recipe): Array<{ no: number; stage: string; text: string }> {
  const { raw_text, process } = recipe;
  
  const targetText = raw_text.trs_text || raw_text.index_text;
  if (!targetText) {
    return buildStepsFromProcess(process);
  }

  // 문장 단위로 분리
  const sentences = targetText
    .split('.')
    .map(s => s.trim())
    .filter(s => s.length > 0);

  // 스테이지별 키워드 사전 구축
  const stageMetadata = process.map(p => {
    const keywords = new Set<string>();
    keywords.add(p.stage); // 스테이지 명칭 자체 (밑술, 덧술 등)
    
    // 재료명 추가
    p.ingredients.forEach(ing => keywords.add(ing.name));
    
    // 액션명 및 연관 키워드 추가
    p.actions.forEach(act => {
      keywords.add(act);
      if (ACTION_KEYWORDS[act]) {
        ACTION_KEYWORDS[act].forEach(k => keywords.add(k));
      }
    });

    return {
      stage: p.stage,
      keywords: Array.from(keywords)
    };
  });

  const steps: Array<{ no: number; stage: string; text: string }> = [];
  let lastInferredStage = process[0]?.stage || '과정';

  sentences.forEach((sentence, index) => {
    let bestStage = '';
    let maxMatches = 0;

    // 각 스테이지 메타데이터와 대조하여 가장 많이 일치하는 스테이지 선택
    stageMetadata.forEach(meta => {
      let matches = 0;
      meta.keywords.forEach(kw => {
        if (sentence.includes(kw)) matches++;
      });
      
      // 단순히 포함 여부보다 스테이지 명칭이 직접 언급되면 우선순위 부여
      if (sentence.includes(meta.stage)) matches += 5;

      if (matches > maxMatches) {
        maxMatches = matches;
        bestStage = meta.stage;
      }
    });

    // 추론에 성공하면 업데이트, 아니면 이전 스테이지 유지
    if (bestStage && maxMatches > 0) {
      lastInferredStage = bestStage;
    }

    steps.push({
      no: index + 1,
      stage: lastInferredStage,
      text: sentence,
    });
  });

  return steps;
}

const ProcessSteps: React.FC<ProcessStepsProps> = ({ recipe }) => {
  const steps = parseBrewingSteps(recipe);

  return (
    <div>
      {/* 섹션 제목 */}
      <h2
        style={{
          margin: '0 0 24px',
          fontSize: '26px',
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
          padding: '24px 28px',
          border: '1px solid #eee8df',
          boxShadow: '0 2px 12px rgba(139,115,85,0.06)',
        }}
      >
        {steps.map((step, idx) => {
          const stageColor = STAGE_COLOR[step.stage] ?? '#8a6040';
          return (
            <Box
              key={step.no}
              direction="row"
              gap="medium"
              htmlStyle={{
                alignItems: 'flex-start',
                padding: '14px 0',
                borderBottom: idx < steps.length - 1 ? '1px solid #f5f0ea' : 'none',
              }}
            >
              {/* 번호 뱃지 */}
              <div
                style={{
                  width: '32px',
                  height: '32px',
                  borderRadius: '50%',
                  background: '#e03131',
                  color: '#fff',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: '13px',
                  fontWeight: 800,
                  flexShrink: 0,
                  marginTop: '2px',
                  boxShadow: '0 2px 6px rgba(224,49,49,0.3)',
                }}
              >
                {step.no}
              </div>

              {/* 텍스트 */}
              <p
                style={{
                  margin: 0,
                  fontSize: '15px',
                  color: '#2a1505',
                  lineHeight: 1.7,
                  fontWeight: 400,
                }}
              >
                <span
                  style={{
                    fontWeight: 700,
                    color: stageColor,
                    marginRight: '6px',
                  }}
                >
                  [{step.stage}]
                </span>
                {step.text}
              </p>
            </Box>
          );
        })}
      </Card>
    </div>
  );
};

export default ProcessSteps;

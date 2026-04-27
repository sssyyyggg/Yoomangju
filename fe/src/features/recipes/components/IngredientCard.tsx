import React, { useState, useCallback, useMemo } from 'react';
import type { RecipeIngredient, RecipeStep } from '../types';
import { Card } from '@/shared/components/common/Card';
import { Box } from '@/shared/components/common/Box';

// ─────────────────────────────────────────────────────────────────────────────
// IngredientCard — 재료 목록 + 비례 계산기
// ─────────────────────────────────────────────────────────────────────────────

interface IngredientCardProps {
  process: RecipeStep[];
}

// 재료명 + 단위가 같은 것은 합산하여 총 재료 목록 반환
function aggregateIngredients(process: RecipeStep[]): RecipeIngredient[] {
  const map = new Map<string, RecipeIngredient>();
  for (const step of process) {
    for (const ing of step.ingredients) {
      const key = `${ing.name}::${ing.unit}`;
      const existing = map.get(key);
      if (existing) {
        map.set(key, { ...existing, amount: existing.amount + ing.amount });
      } else {
        map.set(key, { ...ing });
      }
    }
  }
  return Array.from(map.values());
}

function formatAmount(amount: number, unit: string): string {
  if (unit === 'ml') {
    return amount >= 1000 ? `${amount / 1000}L` : `${amount}ml`;
  }
  if (unit === 'g') {
    return amount >= 1000 ? `${amount / 1000}kg` : `${amount}g`;
  }
  return `${amount}${unit}`;
}

const IngredientCard: React.FC<IngredientCardProps> = ({ process }) => {
  const baseIngredients = useMemo(() => aggregateIngredients(process), [process]);

  // 비례 계산기 상태 — 첫 번째 재료의 양을 기준값으로 사용
  const baseRef = baseIngredients[0]?.amount ?? 1;
  const [inputValues, setInputValues] = useState<Record<string, string>>(() => {
    const init: Record<string, string> = {};
    for (const ing of baseIngredients) {
      init[`${ing.name}::${ing.unit}`] = String(
        ing.unit === 'g' || ing.unit === 'ml' ? ing.amount / 1000 : ing.amount
      );
    }
    return init;
  });

  // 첫 번째 재료 기준 비율 계산
  const [ratio, setRatio] = useState(1);

  const handleInputChange = useCallback(
    (key: string, rawValue: string, baseAmount: number, unit: string) => {
      const num = parseFloat(rawValue);
      
      // 입력 값 자체는 즉시 반영 (타이핑 중 0.이나 빈 칸 허용)
      setInputValues((prev) => ({ ...prev, [key]: rawValue }));

      if (!isNaN(num) && num > 0) {
        const displayBase = unit === 'g' || unit === 'ml' ? baseAmount / 1000 : baseAmount;
        const newRatio = num / displayBase;
        setRatio(newRatio);

        // 다른 모든 입력 필드들도 해당 비율에 맞춰 업데이트 (동기화)
        const nextValues: Record<string, string> = {};
        baseIngredients.forEach((ing) => {
          const ingKey = `${ing.name}::${ing.unit}`;
          // 현재 수정 중인 필드는 사용자가 입력한 rawValue 그대로 유지 (소수점 타이핑 등 방해 금지)
          if (ingKey === key) {
            nextValues[ingKey] = rawValue;
          } else {
            const ingBaseDisplay = ing.unit === 'g' || ing.unit === 'ml' ? ing.amount / 1000 : ing.amount;
            const calculated = Math.round(ingBaseDisplay * newRatio * 100) / 100;
            nextValues[ingKey] = String(calculated);
          }
        });
        setInputValues(nextValues);
      }
    },
    [baseIngredients]
  );

  return (
    <Card
      elevation="none"
      radius="large"
      background="white"
      htmlStyle={{
        padding: '28px 32px',
        border: '1px solid #eee8df',
        boxShadow: '0 2px 12px rgba(139,115,85,0.06)',
      }}
    >
      {/* 재료 목록 */}
      <h2
        style={{
          margin: '0 0 18px',
          fontSize: '20px',
          fontWeight: 800,
          color: '#1a0c00',
          letterSpacing: '-0.03em',
        }}
      >
        [재료]
      </h2>

      <ul style={{ margin: '0 0 24px', padding: 0, listStyle: 'none' }}>
        {baseIngredients.map((ing) => (
          <li
            key={`${ing.name}::${ing.unit}`}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '6px 0',
              fontSize: '15px',
              color: '#3a2010',
              borderBottom: '1px dashed #f0ece4',
            }}
          >
            <span style={{ color: '#C4956A', fontWeight: 700, fontSize: '16px' }}>·</span>
            <span style={{ fontWeight: 600 }}>{ing.name}</span>
            <span style={{ color: '#7a6050' }}>{formatAmount(ing.amount, ing.unit)}</span>
            {ing.form && (
              <span
                style={{
                  fontSize: '12px',
                  color: '#bba88a',
                  background: '#fdf5e6',
                  borderRadius: '99px',
                  padding: '1px 8px',
                  border: '1px solid #f0e0c4',
                }}
              >
                {ing.form}
              </span>
            )}
          </li>
        ))}
      </ul>

      {/* 구분선 */}
      <div style={{ height: '1px', background: '#e8e0d5', marginBottom: '22px' }} />

      {/* 비례 계산기 */}
      <h3
        style={{
          margin: '0 0 16px',
          fontSize: '16px',
          fontWeight: 700,
          color: '#3a2010',
          letterSpacing: '-0.02em',
        }}
      >
        예상 수치 계산
      </h3>

      <Box
        htmlStyle={{
          display: 'grid',
          gridTemplateColumns: '1fr auto 1fr',
          gap: '12px 16px',
          alignItems: 'center',
        }}
      >
        {/* 왼쪽: 입력 */}
        <Box direction="column" gap="small" fullWidth>
          {baseIngredients.map((ing) => {
            const key = `${ing.name}::${ing.unit}`;
            const displayUnit = ing.unit === 'g' ? 'kg' : ing.unit === 'ml' ? 'L' : ing.unit;
            return (
              <Box
                key={key}
                direction="row"
                alignItems="center"
                justifyContent="flex-end"
                gap="small"
              >
                <span
                  style={{
                    fontSize: '14px',
                    color: '#5a3a1a',
                    fontWeight: 600,
                  }}
                >
                  {ing.name}
                </span>
                <input
                  type="number"
                  min="0"
                  step="0.1"
                  value={inputValues[key] ?? ''}
                  onChange={(e) =>
                    handleInputChange(key, e.target.value, ing.amount, ing.unit)
                  }
                  style={{
                    width: '72px',
                    height: '36px',
                    border: '1px solid #e0d0be',
                    borderRadius: '8px',
                    padding: '0 8px',
                    fontSize: '14px',
                    textAlign: 'right',
                    color: '#2a1505',
                    fontFamily: 'inherit',
                    outline: 'none',
                    transition: 'border-color 0.15s',
                  }}
                  onFocus={(e) => (e.currentTarget.style.borderColor = '#C4956A')}
                  onBlur={(e) => (e.currentTarget.style.borderColor = '#e0d0be')}
                />
                <span style={{ fontSize: '13px', color: '#9a7a55', minWidth: '20px' }}>
                  {displayUnit}
                </span>
              </Box>
            );
          })}
        </Box>

        {/* 가운데: 화살표 */}
        <div
          style={{
            fontSize: '28px',
            color: '#C4956A',
            padding: '0 8px',
          }}
        >
          →
        </div>

        {/* 오른쪽: 계산 결과 */}
        <Box direction="column" gap="small" fullWidth>
          {baseIngredients.map((ing) => {
            const displayUnit = ing.unit === 'g' ? 'kg' : ing.unit === 'ml' ? 'L' : ing.unit;
            const baseDisplay =
              ing.unit === 'g' || ing.unit === 'ml' ? ing.amount / 1000 : ing.amount;
            const calculated = Math.round(baseDisplay * ratio * 10) / 10;
            return (
              <Box
                key={`${ing.name}::${ing.unit}::result`}
                direction="row"
                alignItems="center"
                gap="small"
              >
                <span
                  style={{
                    fontSize: '14px',
                    color: '#5a3a1a',
                    fontWeight: 600,
                    minWidth: '60px',
                    textAlign: 'right',
                  }}
                >
                  {ing.name}
                </span>
                <Box
                  radius="small"
                  background="white"
                  withBorder
                  htmlStyle={{
                    width: '72px',
                    height: '36px',
                    padding: '0 8px',
                    fontSize: '14px',
                    textAlign: 'right',
                    color: '#C4956A',
                    fontWeight: 700,
                    background: '#fffaf5',
                    borderColor: '#e0d0be',
                    alignItems: 'flex-end',
                    justifyContent: 'center',
                  }}
                >
                  {calculated}
                </Box>
                <span style={{ fontSize: '13px', color: '#9a7a55', minWidth: '20px' }}>
                  {displayUnit}
                </span>
              </Box>
            );
          })}
        </Box>
      </Box>
    </Card>
  );
};

export default IngredientCard;

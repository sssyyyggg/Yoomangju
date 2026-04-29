import React, { useState, useCallback, useMemo } from 'react';
import type { Ingredient } from '../types';
import { Card } from '@/shared/components/common/Card';
import { Box } from '@/shared/components/common/Box';

// ─────────────────────────────────────────────────────────────────────────────
// IngredientCard — 재료 목록 + 비례 계산기
// ─────────────────────────────────────────────────────────────────────────────

interface IngredientCardProps {
  ingredients: Ingredient[];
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

const IngredientCard: React.FC<IngredientCardProps> = ({ ingredients = [] }) => {
  const baseIngredients = ingredients;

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

    </Card>
  );
};

export default IngredientCard;

import React from 'react';
import type { Ingredient } from '../types';
import { Card } from '@/shared/components/common/Card';

// ─────────────────────────────────────────────────────────────────────────────
// IngredientCard — 재료 목록
// ─────────────────────────────────────────────────────────────────────────────

interface IngredientCardProps {
  ingredients: Ingredient[];
}

function formatAmount(amount: number | null | undefined, unit: string | null | undefined): string {
  if (amount == null) return '';
  if (!unit) return `${amount}`;
  if (unit === 'ml') {
    return amount >= 1000 ? `${amount / 1000}L` : `${amount}ml`;
  }
  if (unit === 'g') {
    return amount >= 1000 ? `${amount / 1000}kg` : `${amount}g`;
  }
  return `${amount}${unit}`;
}

const IngredientCard: React.FC<IngredientCardProps> = ({ ingredients = [] }) => {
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
      <h2 className="m-0 mb-[18px] text-[20px] font-[800] text-[#1a0c00] tracking-[-0.03em]">
        [재료]
      </h2>

      <ul className="m-0 mb-6 p-0 list-none">
        {ingredients.map((ing) => (
          <li
            key={`${ing.name}::${ing.unit}`}
            className="flex items-center gap-2 py-[6px] text-[15px] text-[#3a2010] border-b border-dashed border-[#f0ece4]"
          >
            <span className="text-[#C4956A] font-bold text-[16px]">·</span>
            <span className="font-semibold">{ing.name}</span>
            <span className="text-[#7a6050]">{formatAmount(ing.amount, ing.unit)}</span>
            {ing.note && (
              <span className="text-[12px] text-[#bba88a] bg-[#fdf5e6] rounded-full py-[1px] px-2 border border-[#f0e0c4]">
                {ing.note}
              </span>
            )}
          </li>
        ))}
      </ul>

    </Card>
  );
};

export default IngredientCard;

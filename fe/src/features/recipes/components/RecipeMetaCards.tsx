import React from 'react';
import type { RecipeDetail } from '../types';
import { Clock10 } from 'lucide-react';

// ─────────────────────────────────────────────────────────────────────────────
// RecipeMetaCards — 소요시간 / 제조속도 / 계절 정보 카드 3개
// ─────────────────────────────────────────────────────────────────────────────

interface RecipeMetaCardsProps {
  recipe: RecipeDetail;
}

interface MetaCardProps {
  icon: React.ReactNode;
  label: string;
  value: string;
}

const MetaCard: React.FC<MetaCardProps> = ({ icon, label, value }) => (
  <div className="flex-1 basis-0 min-w-[120px] py-6 px-4 bg-white border border-[#eee8df] rounded-2xl shadow-[0_4px_12px_rgba(139,115,85,0.06)] flex flex-col items-center justify-center">
    {/* 아이콘 */}
    <div className="text-[26px] mb-2.5 text-[#C4956A]">{icon}</div>
    <div className="h-[1px] bg-[#f0e6d8] my-2.5 w-10 mx-auto" />
    <p className="m-0 mb-[2px] text-[11px] text-[#bba88a] font-medium">
      {label}
    </p>
    <p className="m-0 text-[15px] font-extrabold text-[#2a1505] tracking-[-0.02em] whitespace-nowrap">
      {value}
    </p>
  </div>
);

const RecipeMetaCards: React.FC<RecipeMetaCardsProps> = ({ recipe }) => {
  const speed = recipe?.speed ?? '-';
  const season = recipe?.season;
  const seasonText = season && season !== '-' ? season : '구분 없음';

  // 계절에 따른 아이콘 결정 로직
  const getSeasonIcon = (s: string | undefined) => {
    if (!s || s === '-' || s === '구분 없음') return '🍃'; // 기본 아이콘
    if (s.includes('봄')) return '🌸';
    if (s.includes('여름')) return '☀️';
    if (s.includes('가을')) return '🍂';
    if (s.includes('겨울')) return '❄️';
    return '🍃';
  };

  return (
    <div className="flex flex-row flex-wrap gap-5">
      <MetaCard 
        icon={<Clock10 size={28} strokeWidth={2.5} />} 
        label="제조속도" 
        value={speed} 
      />
      <MetaCard 
        icon={getSeasonIcon(season)} 
        label="계절" 
        value={seasonText} 
      />
    </div>
  );
};

export default RecipeMetaCards;

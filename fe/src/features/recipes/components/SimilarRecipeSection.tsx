import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { ChevronDown } from "lucide-react";
import type { RecipeClusterItem, RecipeListItem } from "../types";
import { useRecipes } from "../hooks";

// 공통 컴포넌트 임포트 (레이아웃용으로만 활용)
import Box from "@/shared/components/common/Box";
import nurukChatImg from "@/assets/images/nuruk_chat.png";

// ─────────────────────────────────────────────────────────────────────────────
// SimilarRecipeSection — 유사 전통주 추천 섹션 (군집 API 기반)
// GET /api/recipes/cluster/{recipe_id} 응답을 받아 전통주 느낌의 UI로 표시
// ─────────────────────────────────────────────────────────────────────────────

interface SimilarRecipeSectionProps {
  items: RecipeClusterItem[];
  isLoading?: boolean;
}

// 유사도(score) → 시각적 라벨 변환
function getScoreLabel(score: number): { label: string; color: string; bg: string } {
  if (score >= 0.95) return { label: "매우 유사", color: "#7a4010", bg: "rgba(196,149,106,0.18)" };
  if (score >= 0.65) return { label: "유사", color: "#6b5a3a", bg: "rgba(196,149,106,0.12)" };
  return { label: "참고용", color: "#9a8a70", bg: "rgba(196,149,106,0.08)" };
}

// 점수 → 게이지 퍼센트
function scoreToPercent(score: number): number {
  return Math.round(Math.min(Math.max(score, 0), 1) * 100);
}

// ── 개별 카드 ──────────────────────────────────────────────────────────────

interface SimilarCardProps {
  item: RecipeClusterItem;
  index: number;
  allRecipes: RecipeListItem[];
}

const SimilarRecipeCard: React.FC<SimilarCardProps> = ({ item, index, allRecipes }) => {
  const navigate = useNavigate();
  const [hovered, setHovered] = useState(false);
  const { label: scoreLabel, color: scoreColor, bg: scoreBg } = getScoreLabel(item.score);
  const percent = scoreToPercent(item.score);

  // '물' 데이터 제외 처리
  const displayMissingItems = item.missing_items.filter((ing) => ing !== "물");

  const handleNavigate = () => {
    const targetRecipe = allRecipes.find((r) => r.mappingKey === item.recipe_id);
    if (targetRecipe) {
      navigate(`/recipes/${targetRecipe.recipeId}`);
      window.scrollTo(0, 0);
    } else {
      console.warn(`해당 mappingKey(${item.recipe_id})에 매칭되는 숫자 ID를 찾을 수 없습니다.`);
      navigate(`/recipes/${item.recipe_id}`);
      window.scrollTo(0, 0);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      className="w-full h-full"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <Box
        padding="large"
        radius="large"
        onClick={handleNavigate}
        htmlStyle={{
          display: "flex",
          flexDirection: "column",
          height: "100%",
          gap: "14px",
          background: hovered
            ? "linear-gradient(145deg, #fffdf8, #fdf4e4)"
            : "linear-gradient(145deg, #fffefb, #fdf8f0)",
          border: hovered ? "1.5px solid #d4a96a" : "1.5px solid #ecdccc",
          boxShadow: hovered
            ? "0 8px 28px rgba(139,115,85,0.2), 0 2px 8px rgba(196,149,106,0.15)"
            : "0 2px 12px rgba(139,115,85,0.08)",
          transform: hovered ? "translateY(-4px)" : "translateY(0)",
          transition: "all 0.25s cubic-bezier(0.34, 1.56, 0.64, 1)",
          position: "relative",
          overflow: "hidden",
          cursor: "pointer",
          textAlign: "left",
        }}
      >
        <span className="absolute -top-[10px] -right-[10px] text-[70px] opacity-[0.04] leading-none pointer-events-none select-none">
          🍶
        </span>

        {/* 상단: 제목 + 점수 배지 */}
        <Box direction="row" justifyContent="space-between" alignItems="flex-start" gap="small">
          <h4 className="m-0 text-[16px] font-[800] text-[#2a1505] tracking-[-0.03em] leading-[1.3] flex-1">
            {item.title}
          </h4>
          <span
            className="shrink-0 text-[11px] font-bold rounded-full py-[3px] px-[9px]"
            style={{ color: scoreColor, background: scoreBg, border: `1px solid ${scoreColor}30` }}
          >
            {scoreLabel}
          </span>
        </Box>

        {/* 유사도 게이지 바 */}
        <Box direction="column" gap="none">
          <div className="flex justify-between items-center mb-[5px]">
            <span className="text-[11px] text-[#bba88a] font-medium">요소 일치율</span>
            <span className="text-[12px] font-[800] text-[#8a5a28]">{percent}%</span>
          </div>
          <Box
            radius="circle"
            htmlStyle={{ height: "5px", background: "rgba(196,149,106,0.15)", overflow: "hidden" }}
          >
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${percent}%` }}
              transition={{ duration: 1, ease: "easeOut" }}
              className="h-full rounded-full"
              style={{ background: "linear-gradient(90deg, #d4a96a, #C4956A)" }}
            />
          </Box>
        </Box>

        {/* 공통 요소 */}
        {item.matched_items.length > 0 && (
          <div className="flex flex-col gap-2">
            <p className="m-0 text-[11px] font-bold text-[#5a8a50] uppercase">✓ 공통 요소</p>
            <div className="flex flex-wrap gap-1">
              {item.matched_items.slice(0, 4).map((ing) => (
                <span
                  key={ing}
                  className="text-[11.5px] rounded-[4px] px-[7px] py-[2px]"
                  style={{
                    color: "#4a7a40",
                    background: "rgba(90,138,80,0.1)",
                    border: "1px solid rgba(90,138,80,0.2)",
                  }}
                >
                  {ing}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* 차별 요소 */}
        {displayMissingItems.length > 0 && (
          <div className="flex flex-col gap-2">
            <p className="m-0 text-[11px] font-bold text-[#C4956A] uppercase">
              ✦ 이 술에만 있는 요소
            </p>
            <div className="flex flex-wrap gap-1">
              {displayMissingItems.slice(0, 3).map((ing) => (
                <span
                  key={ing}
                  className="text-[11.5px] rounded-[4px] px-[7px] py-[2px]"
                  style={{
                    color: "#8a5a28",
                    background: "rgba(196,149,106,0.12)",
                    border: "1px solid rgba(196,149,106,0.25)",
                  }}
                >
                  {ing}
                </span>
              ))}
            </div>
          </div>
        )}

        <div className="flex justify-end mt-auto pt-1">
          <span
            className={`text-[12px] text-[#C4956A] font-bold transition-all duration-200 ease-in-out ${hovered ? "opacity-100" : "opacity-0"}`}
          >
            레시피 보기 →
          </span>
        </div>
      </Box>
    </motion.div>
  );
};

// ── 스켈레톤 로딩 카드 ──────────────────────────────────────────────────────

const SkeletonCard: React.FC = () => (
  <Box
    padding="large"
    radius="large"
    htmlStyle={{ background: "#fdf8f0", border: "1.5px solid #ecdccc", gap: "14px" }}
  >
    {[60, 90, 40, 70].map((w, i) => (
      <div
        key={i}
        className={`${i === 0 ? "h-5" : "h-3"} rounded-[6px]`}
        style={{
          width: `${w}%`,
          background: "linear-gradient(90deg, #f0e4d4 25%, #f9f0e4 50%, #f0e4d4 75%)",
          backgroundSize: "200% 100%",
          animation: "shimmer 1.4s infinite",
        }}
      />
    ))}
  </Box>
);

// ── 메인 섹션 컴포넌트 ───────────────────────────────────────────────────────

const SimilarRecipeSection: React.FC<SimilarRecipeSectionProps> = ({ items, isLoading }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const { data: recipeResponse } = useRecipes();
  const allRecipes = recipeResponse?.data ?? [];

  if (!isLoading && items.length === 0) return null;

  return (
    <Box htmlStyle={{ width: "100%" }}>
      <style>{`
        @keyframes shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }
      `}</style>

      {/* 섹션 헤더 (클릭 시 토글) */}
      {/* 섹션 헤더 (클릭 시 토글) */}
      <div
        onClick={() => setIsExpanded(!isExpanded)}
        className="flex flex-row justify-between items-center pb-2 mb-6 border-b-2 border-[#f0e4d4] cursor-pointer"
      >
        <div className="flex flex-row items-center gap-0">
          <img
            src={nurukChatImg}
            alt="AI 추천 아이콘"
            className="w-[80px] h-[80px] object-contain drop-shadow-[0_2px_8px_rgba(196,149,106,0.3)] mt-3"
          />
          <div className="flex flex-col ml-4">
            <h3 className="m-0 text-[20px] font-[800] text-[#2a1505] tracking-[-0.04em]">
              전통의 맥을 잇는 유사 술
            </h3>
            <p className="mt-[2px] mb-0 text-[13px] text-[#bba88a] font-medium">
              AI가 재료 구성을 분석해 선별한 비슷한 전통주입니다
            </p>
          </div>
        </div>

        <motion.div
          animate={{ rotate: isExpanded ? 180 : 0 }}
          transition={{ duration: 0.3, ease: "easeInOut" }}
          className="text-[#C4956A] flex items-center"
        >
          <ChevronDown size={28} />
        </motion.div>
      </div>

      {/* 펼쳐지는 영역 */}
      <AnimatePresence initial={false}>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.4, ease: [0.04, 0.62, 0.23, 0.98] }}
            style={{ overflow: "hidden" }}
          >
            <div
              className="grid gap-6 pt-4 pb-10 px-4"
              style={{ gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))" }}
            >
              {isLoading
                ? Array.from({ length: 3 }).map((_, i) => <SkeletonCard key={i} />)
                : items.map((item, i) => (
                    <SimilarRecipeCard
                      key={item.recipe_id}
                      item={item}
                      index={i}
                      allRecipes={allRecipes}
                    />
                  ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </Box>
  );
};

export default SimilarRecipeSection;

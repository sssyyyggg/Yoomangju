import React, { useState, useEffect, useCallback } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import AppHeader from "@/shared/components/layout/AppHeader";
import { Box } from "@/shared/components/common/Box";
import { Button } from "@/shared/components/common/Button";
import RecipeHeader from "@/features/recipes/components/RecipeHeader";
import RecipeMetaCards from "@/features/recipes/components/RecipeMetaCards";
import IngredientCard from "@/features/recipes/components/IngredientCard";
import ProcessSteps from "@/features/recipes/components/ProcessSteps";
import SourceNote from "@/features/recipes/components/SourceNote";
import SimilarRecipeSection from "@/features/recipes/components/SimilarRecipeSection";

import { useRecipeDetail, useRecipeCluster } from "@/features/recipes/hooks";
import type { RecipeFilters } from "@/features/recipes/types";

type RecipeListRouteState = {
  recipeFilters?: {
    inputValue: string;
    searchQuery: string;
    filters: RecipeFilters;
    isFilterOpen: boolean;
  };
};

const RecipeDetailPage: React.FC = () => {
  const { recipeId } = useParams<{ recipeId: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const recipeFilters = (location.state as RecipeListRouteState | null)?.recipeFilters;
  const [showScrollTop, setShowScrollTop] = useState(false);

  // ── API 훅 연결 ───────────────────────────────────────────────
  const { data: response, isLoading, isError } = useRecipeDetail(Number(recipeId));
  const recipe = response?.data;

  // 군집(유사 레시피) 조회: 레시피 상세 정보의 mappingKey를 식별자로 사용합니다.
  const { data: clusterData, isLoading: isClusterLoading } = useRecipeCluster(recipe?.mappingKey);

  // 스크롤 위치 감지 → 스크롤 상단 버튼 표시 여부
  useEffect(() => {
    const handleScroll = () => setShowScrollTop(window.scrollY > 300);
    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  const handleScrollTop = useCallback(() => {
    window.scrollTo({ top: 0 });
  }, []);

  const handleBackToRecipes = useCallback(() => {
    navigate("/recipes", recipeFilters ? { state: { recipeFilters } } : undefined);
  }, [navigate, recipeFilters]);

  // ── 로딩 / 에러 / 없는 레시피 처리 ─────────────────────────────────────
  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#fffdf9]">
        <AppHeader />
        <div className="text-center py-[120px] px-5 text-[#bba88a]">
          <p className="text-[16px]">레시피 정보를 가져오는 중입니다...</p>
        </div>
      </div>
    );
  }

  if (isError || !recipe) {
    return (
      <div className="min-h-screen bg-[#fffdf9]">
        <AppHeader />
        <div className="text-center py-[120px] px-5 text-[#bba88a]">
          <span className="text-[52px] block mb-4">🍶</span>
          <p className="text-[18px] font-bold">레시피를 찾을 수 없습니다.</p>
          <button
            type="button"
            onClick={handleBackToRecipes}
            className="mt-5 py-[10px] px-6 bg-[#C4956A] text-white border-none rounded-full text-[14px] font-bold cursor-pointer"
          >
            레시피 목록으로
          </button>
        </div>
      </div>
    );
  }

  return (
    <div
      className="min-h-screen font-pretendard bg-fixed"
      style={{
        background: "linear-gradient(160deg, #fffdf9 0%, #fdf5e6 60%, #f9edd8 100%)",
      }}
    >
      <AppHeader />

      <Box
        direction="column"
        htmlStyle={{ maxWidth: "900px", margin: "0 auto", padding: "20px 24px 100px" }}
      >
        {/* ── 뒤로가기 버튼 ── */}
        <Box htmlStyle={{ marginBottom: "20px" }}>
          <Button
            variant="weak"
            color="dark"
            size="small"
            onClick={handleBackToRecipes}
            htmlStyle={{
              background: "rgba(139, 115, 85, 0.05)",
              color: "#8b7355",
              padding: "0 12px",
              border: "1px solid rgba(139, 115, 85, 0.1)",
              borderRadius: "20px",
              width: "fit-content",
            }}
          >
            ← 뒤로가기
          </Button>
        </Box>

        {/* ── 헤더 영역: 제목 + 메타 카드 ── */}
        <Box
          className="recipe-header-grid"
          htmlStyle={{
            display: "grid",
            gridTemplateColumns: "1fr auto",
            gap: "48px",
            alignItems: "flex-end",
            marginBottom: "60px",
          }}
        >
          <Box htmlStyle={{ minWidth: 0 }}>
            <RecipeHeader recipe={recipe} />
          </Box>
          <Box htmlStyle={{ minWidth: "400px" }}>
            <RecipeMetaCards recipe={recipe} />
          </Box>
        </Box>

        {/* ── 재료 + 비례 계산기 ── */}
        <Box htmlStyle={{ marginBottom: "80px" }}>
          <IngredientCard ingredients={recipe?.ingredients || []} />
        </Box>

        {/* ── 만드는 법 ── */}
        <Box direction="column">
          <ProcessSteps recipe={recipe} />
          <SourceNote recipe={recipe} />
        </Box>

        {/* ── 유사 전통주 추천 ── */}
        <Box htmlStyle={{ marginTop: "60px" }}>
          <SimilarRecipeSection
            items={clusterData?.data?.result ?? (clusterData as any)?.result ?? []}
            isLoading={isClusterLoading}
          />
        </Box>
      </Box>

      {/* ── 스크롤 상단 버튼 ── */}
      {showScrollTop && (
        <button
          type="button"
          onClick={handleScrollTop}
          aria-label="페이지 최상단으로 이동"
          className="fixed bottom-9 right-8 w-[50px] h-[50px] rounded-full text-white bg-[#C4956A] border-none cursor-pointer text-[20px] flex items-center justify-center z-[100] transition-all duration-200 shadow-[0_4px_16px_rgba(139,115,85,0.35)] hover:-translate-y-[3px] hover:shadow-[0_8px_24px_rgba(139,115,85,0.45)]"
        >
          ∧
        </button>
      )}

      {/* 반응형 미디어쿼리 */}
      <style>{`
        @media (max-width: 700px) {
          main > div:nth-child(2),
          .recipe-header-grid {
            grid-template-columns: 1fr !important;
          }
          .recipe-header-grid > div:last-child {
            min-width: unset !important;
          }
        }
      `}</style>
    </div>
  );
};

export default RecipeDetailPage;

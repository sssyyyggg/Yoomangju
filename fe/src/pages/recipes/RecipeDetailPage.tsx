import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import AppHeader from '@/shared/components/layout/AppHeader';
import { Box } from '@/shared/components/common/Box';
import { Button } from '@/shared/components/common/Button';
import RecipeHeader from '@/features/recipes/components/RecipeHeader';
import RecipeMetaCards from '@/features/recipes/components/RecipeMetaCards';
import IngredientCard from '@/features/recipes/components/IngredientCard';
import ProcessSteps from '@/features/recipes/components/ProcessSteps';
import SourceNote from '@/features/recipes/components/SourceNote';
import SimilarRecipeSection from '@/features/recipes/components/SimilarRecipeSection';

import { useRecipeDetail, useRecipeCluster } from '@/features/recipes/hooks';

const RecipeDetailPage: React.FC = () => {
  const { recipeId } = useParams<{ recipeId: string }>();
  const navigate = useNavigate();
  const [showScrollTop, setShowScrollTop] = useState(false);

  // ── API 훅 연결 ───────────────────────────────────────────────
  const { data: response, isLoading, isError } = useRecipeDetail(Number(recipeId));
  const recipe = response?.data;
  
  // 군집(유사 레시피) 조회: 레시피 상세 정보의 mappingKey를 식별자로 사용합니다.
  const { data: clusterData, isLoading: isClusterLoading } = useRecipeCluster(recipe?.mappingKey);

  // 스크롤 위치 감지 → 스크롤 상단 버튼 표시 여부
  useEffect(() => {
    const handleScroll = () => setShowScrollTop(window.scrollY > 300);
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleScrollTop = useCallback(() => {
    window.scrollTo({ top: 0 });
  }, []);


  // ── 로딩 / 에러 / 없는 레시피 처리 ─────────────────────────────────────
  if (isLoading) {
    return (
      <div style={{ minHeight: '100vh', background: '#fffdf9' }}>
        <AppHeader />
        <div style={{ textAlign: 'center', padding: '120px 20px', color: '#bba88a' }}>
          <p style={{ fontSize: '16px' }}>레시피 정보를 가져오는 중입니다...</p>
        </div>
      </div>
    );
  }

  if (isError || !recipe) {
    return (
      <div style={{ minHeight: '100vh', background: '#fffdf9' }}>
        <AppHeader />
        <div style={{ textAlign: 'center', padding: '120px 20px', color: '#bba88a' }}>
          <span style={{ fontSize: '52px', display: 'block', marginBottom: '16px' }}>🍶</span>
          <p style={{ fontSize: '18px', fontWeight: 700 }}>레시피를 찾을 수 없습니다.</p>
          <button
            type="button"
            onClick={() => navigate('/recipes')}
            style={{
              marginTop: '20px',
              padding: '10px 24px',
              background: '#C4956A',
              color: '#fff',
              border: 'none',
              borderRadius: '99px',
              fontSize: '14px',
              fontWeight: 700,
              cursor: 'pointer',
            }}
          >
            레시피 목록으로
          </button>
        </div>
      </div>
    );
  }

  return (
    <div
      style={{
        minHeight: '100vh',
        background: 'linear-gradient(160deg, #fffdf9 0%, #fdf5e6 60%, #f9edd8 100%)',
        backgroundAttachment: 'fixed',
        fontFamily:
          "'Pretendard Variable', Pretendard, -apple-system, BlinkMacSystemFont, 'Noto Sans KR', sans-serif",
      }}
    >
      <AppHeader />

      <Box
        direction="column"
        htmlStyle={{ maxWidth: '900px', margin: '0 auto', padding: '20px 24px 100px' }}
      >
        {/* ── 뒤로가기 버튼 ── */}
        <Box htmlStyle={{ marginBottom: '20px' }}>
          <Button
            variant="weak"
            color="dark"
            size="small"
            onClick={() => navigate('/recipes')}
            htmlStyle={{
              background: 'rgba(139, 115, 85, 0.05)',
              color: '#8b7355',
              padding: '0 12px',
              border: '1px solid rgba(139, 115, 85, 0.1)',
              borderRadius: '20px',
              width: 'fit-content',
            }}
          >
            ← 뒤로가기
          </Button>
        </Box>

        {/* ── 헤더 영역: 제목 + 메타 카드 ── */}
        <Box
          className="recipe-header-grid"
          htmlStyle={{
            display: 'grid',
            gridTemplateColumns: '1fr auto',
            gap: '48px',
            alignItems: 'flex-start',
            marginBottom: '60px',
          }}
        >
          <Box htmlStyle={{ minWidth: 0 }}>
            <RecipeHeader recipe={recipe} />
          </Box>
          <Box htmlStyle={{ minWidth: '400px' }}>
            <RecipeMetaCards recipe={recipe} />
          </Box>
        </Box>



        {/* ── 재료 + 비례 계산기 ── */}
        <Box htmlStyle={{ marginBottom: '80px' }}>
          <IngredientCard ingredients={recipe?.ingredients || []} />
        </Box>

        {/* ── 만드는 법 ── */}
        <Box direction="column">
          <ProcessSteps recipe={recipe} />
          <SourceNote recipe={recipe} />
        </Box>

        {/* ── 유사 전통주 추천 ── */}
        <Box htmlStyle={{ marginTop: '60px' }}>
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
          style={{
            position: 'fixed',
            bottom: '36px',
            right: '32px',
            width: '50px',
            height: '50px',
            borderRadius: '50%',
            background: '#C4956A',
            color: '#fff',
            border: 'none',
            cursor: 'pointer',
            fontSize: '20px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: '0 4px 16px rgba(139,115,85,0.35)',
            transition: 'transform 0.18s, box-shadow 0.18s',
            zIndex: 100,
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.transform = 'translateY(-3px)';
            e.currentTarget.style.boxShadow = '0 8px 24px rgba(139,115,85,0.45)';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.transform = 'translateY(0)';
            e.currentTarget.style.boxShadow = '0 4px 16px rgba(139,115,85,0.35)';
          }}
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

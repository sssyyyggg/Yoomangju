import React, { useState, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import AppHeader from '@/shared/components/layout/AppHeader';
import type { RecipeFilters } from '@/features/recipes/types';
import { FILTER_ALL } from '@/features/recipes/types';
import { MOCK_RECIPES } from '@/features/recipes/mockData';
import { filterRecipes, paginateRecipes, getTotalPages } from '@/features/recipes/utils';
import RecipeCard from '@/features/recipes/components/RecipeCard';
import RecipeFilterBar, { createDefaultFilters } from '@/features/recipes/components/RecipeFilterBar';
import RecipePagination from '@/features/recipes/components/RecipePagination';
import Input from '@/shared/components/common/Input';
import Button from '@/shared/components/common/Button';

const PAGE_SIZE = 9; // 한 페이지당 카드 수

// ─────────────────────────────────────────────────────────────────────────────
// RecipesPage — 전통주 레시피 검색/목록 페이지
// 추후: 모든 mock 데이터를 API 응답으로 교체하고 필터를 query params로 전달
// ─────────────────────────────────────────────────────────────────────────────
const RecipesPage: React.FC = () => {
  // ── 상태 ──────────────────────────────────────────────────────
  const [searchQuery, setSearchQuery] = useState('');
  const [filters, setFilters] = useState<RecipeFilters>(createDefaultFilters);
  const [isFilterOpen, setIsFilterOpen] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);

  // ── 필터링 + 페이지네이션 ─────────────────────────────────────
  const filteredRecipes = useMemo(
    () => filterRecipes(MOCK_RECIPES, searchQuery, filters),
    [searchQuery, filters]
  );

  const totalPages = getTotalPages(filteredRecipes.length, PAGE_SIZE);
  const pagedRecipes = useMemo(
    () => paginateRecipes(filteredRecipes, currentPage, PAGE_SIZE),
    [filteredRecipes, currentPage]
  );

  // ── 핸들러 ───────────────────────────────────────────────────
  const handleSearchChange = useCallback((value: string) => {
    setSearchQuery(value);
    setCurrentPage(1);
  }, []);

  const handleFilterChange = useCallback((key: keyof RecipeFilters, value: any) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setCurrentPage(1);
  }, []);

  const handleResetFilters = useCallback(() => {
    setFilters(createDefaultFilters());
    setSearchQuery('');
    setCurrentPage(1);
  }, []);

  const navigate = useNavigate();

  const handleRecipeClick = useCallback((recipeId: string) => {
    // 추후: 백엔드 API의 실제 recipe_id로 연동
    navigate(`/recipes/${recipeId}`);
  }, [navigate]);

  // 현재 필터가 하나라도 활성화되어 있는지 체크
  const hasActiveFilters =
    searchQuery.trim() ||
    Object.values(filters).some((v) =>
      Array.isArray(v) ? !v.includes(FILTER_ALL) : v !== FILTER_ALL
    );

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

      <main style={{ maxWidth: '1100px', margin: '0 auto', padding: '48px 28px 80px' }}>

        {/* ── 페이지 타이틀 ── */}
        <div style={{ textAlign: 'center', marginBottom: '40px' }}>
          <h1
            style={{
              margin: '0 0 8px',
              fontSize: 'clamp(24px, 4vw, 36px)',
              fontWeight: 800,
              color: '#2a1505',
              letterSpacing: '-0.04em',
              lineHeight: 1.25,
            }}
          >
            전통주 레시피를 만나보세요
          </h1>
          <p style={{ margin: 0, fontSize: '14px', color: '#9a7a55', fontWeight: 500 }}>
            {MOCK_RECIPES.length}개의 전통주 레시피가 준비되어 있습니다
          </p>
        </div>

        {/* ── 검색 인풋 ── */}
        <div style={{ maxWidth: '520px', margin: '0 auto 32px' }}>
          <Input
            value={searchQuery}
            onChange={handleSearchChange}
            placeholder="재료, 술, 누룩 종류 등..."
            icon="🔍"
          />
        </div>

        {/* ── 필터 바 ── */}
        <div style={{ marginBottom: '24px' }}>
          <RecipeFilterBar
            filters={filters}
            onFilterChange={handleFilterChange}
            isOpen={isFilterOpen}
            onToggle={() => setIsFilterOpen((v) => !v)}
          />
        </div>

        {/* ── 결과 요약 + 초기화 버튼 ── */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            marginBottom: '20px',
          }}
        >
          <p style={{ margin: 0, fontSize: '14px', color: '#9a7a55', fontWeight: 500 }}>
            <span style={{ fontWeight: 700, color: '#5c3d1e' }}>{filteredRecipes.length}</span>개의 레시피
            {hasActiveFilters && ' (필터 적용 중)'}
          </p>
          {hasActiveFilters && (
            <Button
              color="dark"
              variant="weak"
              size="small"
              onClick={handleResetFilters}
              htmlStyle={{ borderRadius: '99px', fontWeight: 600, fontSize: '12px' }}
            >
              ✕ 필터 초기화
            </Button>
          )}
        </div>

        {/* ── 레시피 카드 그리드 ── */}
        {pagedRecipes.length === 0 ? (
          <EmptyState onReset={handleResetFilters} hasFilters={!!hasActiveFilters} />
        ) : (
          <>
            <style>{`
              .recipe-grid {
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 14px;
              }
              @media (max-width: 900px) {
                .recipe-grid { grid-template-columns: repeat(2, 1fr); }
              }
              @media (max-width: 540px) {
                .recipe-grid { grid-template-columns: 1fr; }
              }
            `}</style>
            <div className="recipe-grid">
              {pagedRecipes.map((recipe) => (
                <RecipeCard
                  key={recipe.recipe_id}
                  recipe={recipe}
                  onClick={handleRecipeClick}
                />
              ))}
            </div>
          </>
        )}

        {/* ── 페이지네이션 ── */}
        <RecipePagination
          currentPage={currentPage}
          totalPages={totalPages}
          onPageChange={setCurrentPage}
        />
      </main>
    </div>
  );
};

// ── 빈 상태 컴포넌트 ─────────────────────────────
const EmptyState: React.FC<{ onReset: () => void; hasFilters: boolean }> = ({
  onReset,
  hasFilters,
}) => (
  <div
    style={{
      textAlign: 'center',
      padding: '64px 20px',
      color: '#c0a880',
    }}
  >
    <span style={{ fontSize: '52px', display: 'block', marginBottom: '16px', opacity: 0.6 }}>
      🍶
    </span>
    <p style={{ margin: '0 0 6px', fontSize: '16px', fontWeight: 700, color: '#9a7a55' }}>
      해당하는 레시피가 없습니다
    </p>
    <p style={{ margin: '0 0 20px', fontSize: '13px', color: '#bba88a' }}>
      {hasFilters ? '다른 검색어나 필터를 시도해보세요.' : '레시피 데이터를 불러오는 중입니다.'}
    </p>
    {hasFilters && (
      <Button
        color="primary"
        variant="fill"
        size="medium"
        onClick={onReset}
        htmlStyle={{ borderRadius: '99px', marginTop: '16px', boxShadow: '0 3px 10px rgba(196,149,106,0.35)' }}
      >
        필터 초기화
      </Button>
    )}
  </div>
);

export default RecipesPage;

import React, { useState, useMemo, useCallback, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import AppHeader from '@/shared/components/layout/AppHeader';
import type { RecipeFilters } from '@/features/recipes/types';
import { FILTER_ALL } from '@/features/recipes/types';
import RecipeCard from '@/features/recipes/components/RecipeCard';
import RecipeFilterBar, { createDefaultFilters } from '@/features/recipes/components/RecipeFilterBar';
import Input from '@/shared/components/common/Input';
import { useInfiniteSearchRecipes } from '@/features/recipes/hooks';

const PAGE_SIZE = 9;

const RecipesPage: React.FC = () => {
  const [inputValue, setInputValue] = useState(''); // 입력 중인 텍스트 (타이핑 시)
  const [searchQuery, setSearchQuery] = useState(''); // 실제 검색에 사용될 텍스트 (엔터 시)
  const [filters, setFilters] = useState<RecipeFilters>(createDefaultFilters);
  const [isFilterOpen, setIsFilterOpen] = useState(true);

  // 무한 스크롤 감지용 ref
  const observerTarget = useRef<HTMLDivElement>(null);

  const condition = useMemo(() => ({
    keyword: searchQuery.trim() || undefined,
    categoryType: filters.category_type.includes(FILTER_ALL) ? undefined : filters.category_type.join(','),
    categoryGrain: filters.category_grain.includes(FILTER_ALL) ? undefined : filters.category_grain.join(','),
    categoryMash: filters.category_mash.includes(FILTER_ALL) ? undefined : filters.category_mash.join(','),
    season: filters.season.includes(FILTER_ALL) ? undefined : filters.season.join(','),
    literatureId: filters.literatureId,
  }), [searchQuery, filters]);

  // 무한 스크롤 훅 적용
  const { 
    data, 
    isLoading, 
    isError, 
    fetchNextPage, 
    hasNextPage, 
    isFetchingNextPage 
  } = useInfiniteSearchRecipes(condition, PAGE_SIZE);

  // 모든 페이지의 데이터를 하나의 배열로 합치기
  const recipes = useMemo(() => {
    return data?.pages.flatMap((page) => page.data.data) || [];
  }, [data]);

  // 전체 개수는 첫 번째 페이지의 메타 정보에서 가져옴
  const totalElements = data?.pages[0]?.data.meta.totalElements || 0;

  // ── Intersection Observer 세팅 ──
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting && hasNextPage && !isFetchingNextPage) {
          fetchNextPage();
        }
      },
      { threshold: 0.5 }
    );

    if (observerTarget.current) {
      observer.observe(observerTarget.current);
    }

    return () => observer.disconnect();
  }, [hasNextPage, isFetchingNextPage, fetchNextPage]);

  // ── 핸들러 ───────────────────────────────────────────────────
  const handleInputChange = useCallback((value: string) => {
    setInputValue(value);
  }, []);

  const handleFilterChange = useCallback((key: keyof RecipeFilters, value: any) => {
    setFilters((prev) => {
      const current = prev[key];
      if (key === 'season') {
        if (value === FILTER_ALL) return { ...prev, [key]: [FILTER_ALL] };
        const next = Array.isArray(current)
          ? current.includes(value) ? current.filter((v) => v !== value) : [...current.filter((v) => v !== FILTER_ALL), value]
          : [value];
        return { ...prev, [key]: next.length === 0 ? [FILTER_ALL] : next };
      }
      // source_name은 단일 문자열로 처리하되, literatureId가 함께 올 경우 처리
      if (key === 'source_name') {
        if (typeof value === 'object' && value !== null) {
          return { ...prev, source_name: value.title, literatureId: value.id };
        }
        return { ...prev, [key]: value, literatureId: undefined };
      }

      const isAlreadySelected = Array.isArray(current) ? current.includes(value) : current === value;
      const nextValue = isAlreadySelected || value === FILTER_ALL ? [FILTER_ALL] : [value];
      return { ...prev, [key]: nextValue };
    });
  }, []);

  const handleResetFilters = useCallback(() => {
    setFilters(createDefaultFilters());
    setInputValue('');
    setSearchQuery('');
  }, []);

  const navigate = useNavigate();
  const [isNavigatingToDetail, setIsNavigatingToDetail] = useState(false);

  const handleRecipeClick = useCallback((recipeId: string) => {
    if (isNavigatingToDetail) return;
    
    setIsNavigatingToDetail(true);
    navigate(`/recipes/${recipeId}`);
    
    setTimeout(() => setIsNavigatingToDetail(false), 500);
  }, [navigate, isNavigatingToDetail]);

  const hasActiveFilters = searchQuery.trim() || Object.values(filters).some((v) => 
    Array.isArray(v) ? !v.includes(FILTER_ALL) : v !== FILTER_ALL
  );

  // ── 상단 이동 버튼 로직 ──
  const [showScrollTop, setShowScrollTop] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setShowScrollTop(window.scrollY > 400);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const scrollToTop = () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div style={{ minHeight: '100vh', background: 'linear-gradient(160deg, #fffdf9 0%, #fdf5e6 60%, #f9edd8 100%)' }}>
      <AppHeader />
      <main style={{ maxWidth: '1100px', margin: '0 auto', padding: '40px 24px 60px' }}>
        
        <div style={{ textAlign: 'center', marginBottom: '32px' }}>
          <h1 style={{ margin: '0 0 8px', fontSize: '28px', fontWeight: 800, color: '#2a1505' }}>전통주 레시피</h1>
          <p style={{ margin: 0, fontSize: '14px', color: '#9a7a55' }}>{totalElements}개의 전통주 레시피가 있습니다</p>
        </div>

        <div style={{ maxWidth: '500px', margin: '0 auto 28px' }}>
          <Input 
            value={inputValue} 
            onChange={handleInputChange} 
            onEnter={() => setSearchQuery(inputValue)}
            placeholder="검색어 입력 후 엔터를 눌러주세요" 
            icon="🔍" 
          />
        </div>

        <div style={{ marginBottom: '20px' }}>
          <RecipeFilterBar filters={filters} onFilterChange={handleFilterChange} isOpen={isFilterOpen} onToggle={() => setIsFilterOpen(!isFilterOpen)} />
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <p style={{ margin: 0, fontSize: '13px', color: '#9a7a55', fontWeight: 600 }}>총 {totalElements}건</p>
          {hasActiveFilters && (
            <button onClick={handleResetFilters} style={{ background: 'none', border: 'none', color: '#5c3d1e', fontSize: '12px', fontWeight: 700, cursor: 'pointer', padding: '4px 8px' }}>
              ✕ 필터 초기화
            </button>
          )}
        </div>

        {/* 그리드 영역 */}
        <div style={{ minHeight: '400px', position: 'relative', marginBottom: '40px' }}>
          {isLoading ? (
            <div style={{ textAlign: 'center', padding: '80px 0', color: '#8B7355' }}>데이터 로딩 중...</div>
          ) : isError ? (
            <div style={{ textAlign: 'center', padding: '80px 0', color: '#d32f2f' }}>데이터를 불러올 수 없습니다.</div>
          ) : recipes.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '80px 0', color: '#9a7a55' }}>검색 결과가 없습니다.</div>
          ) : (
            <>
              <div style={{ 
                display: 'grid', 
                gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', 
                gap: '16px',
                pointerEvents: isNavigatingToDetail ? 'none' : 'auto'
              }}>
                {recipes.map((recipe: any) => (
                  <RecipeCard key={recipe.recipeId} recipe={recipe} onClick={handleRecipeClick} />
                ))}
              </div>

              <div ref={observerTarget} style={{ padding: '40px 0', textAlign: 'center' }}>
                {isFetchingNextPage ? (
                  <p style={{ color: '#8B7355', fontSize: '14px' }}>더 불러오는 중...</p>
                ) : hasNextPage ? (
                  <p style={{ color: '#d5c8ba', fontSize: '14px' }}>스크롤을 내리면 더 많은 레시피가 나타납니다.</p>
                ) : (
                  recipes.length > 0 && <p style={{ color: '#d5c8ba', fontSize: '14px' }}>모든 레시피를 다 불러왔습니다.</p>
                )}
              </div>
            </>
          )}
        </div>

        {/* 상단 이동 버튼 */}
        <button
          onClick={scrollToTop}
          style={{
            position: 'fixed',
            bottom: '40px',
            right: '40px',
            width: '56px',
            height: '56px',
            borderRadius: '50%',
            background: 'linear-gradient(135deg, #C4956A, #a07040)',
            color: 'white',
            border: 'none',
            cursor: 'pointer',
            boxShadow: '0 4px 16px rgba(139, 115, 85, 0.3)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '24px',
            transition: 'all 0.3s ease',
            opacity: showScrollTop ? 1 : 0,
            visibility: showScrollTop ? 'visible' : 'hidden',
            transform: showScrollTop ? 'translateY(0)' : 'translateY(20px)',
            zIndex: 1000
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.transform = 'translateY(-5px)';
            e.currentTarget.style.boxShadow = '0 6px 20px rgba(139, 115, 85, 0.4)';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.transform = 'translateY(0)';
            e.currentTarget.style.boxShadow = '0 4px 16px rgba(139, 115, 85, 0.3)';
          }}
        >
          ↑
        </button>
      </main>
    </div>
  );
};

export default RecipesPage;

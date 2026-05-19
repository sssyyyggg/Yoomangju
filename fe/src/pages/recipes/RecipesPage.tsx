import React, { useState, useMemo, useCallback, useRef, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import AppHeader from '@/shared/components/layout/AppHeader';
import type { RecipeFilters } from '@/features/recipes/types';
import { FILTER_ALL } from '@/features/recipes/types';
import RecipeCard from '@/features/recipes/components/RecipeCard';
import RecipeFilterBar, { createDefaultFilters } from '@/features/recipes/components/RecipeFilterBar';
import Input from '@/shared/components/common/Input';
import { useInfiniteSearchRecipes } from '@/features/recipes/hooks';

const PAGE_SIZE = 9;

type RecipeListRouteState = {
  recipeFilters?: {
    inputValue: string;
    searchQuery: string;
    filters: RecipeFilters;
    isFilterOpen: boolean;
  };
};

const RecipesPage: React.FC = () => {
  const location = useLocation();
  const restoredRouteState = (location.state as RecipeListRouteState | null)?.recipeFilters;
  const [inputValue, setInputValue] = useState(restoredRouteState?.inputValue ?? ''); // 입력 중인 텍스트 (타이핑 시)
  const [searchQuery, setSearchQuery] = useState(restoredRouteState?.searchQuery ?? ''); // 실제 검색에 사용될 텍스트 (엔터 시)
  const [filters, setFilters] = useState<RecipeFilters>(
    restoredRouteState?.filters ?? createDefaultFilters
  );
  const [isFilterOpen, setIsFilterOpen] = useState(restoredRouteState?.isFilterOpen ?? true);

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
    navigate(`/recipes/${recipeId}`, {
      state: {
        recipeFilters: {
          inputValue,
          searchQuery,
          filters,
          isFilterOpen,
        },
      },
    });
    
    setTimeout(() => setIsNavigatingToDetail(false), 500);
  }, [filters, inputValue, isFilterOpen, isNavigatingToDetail, navigate, searchQuery]);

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
    <div className="min-h-screen" style={{ background: 'linear-gradient(160deg, #fffdf9 0%, #fdf5e6 60%, #f9edd8 100%)' }}>
      <AppHeader />
      <main className="max-w-[1100px] mx-auto pt-6 md:pt-10 px-3 md:px-6 pb-[60px]">
        
        <div className="text-center mb-6 md:mb-8">
          <h1 className="m-0 mb-2 text-[22px] md:text-[28px] font-[800] text-[#2a1505]">전통주 레시피</h1>
          <p className="m-0 text-[13px] md:text-[14px] text-[#9a7a55]">{totalElements}개의 전통주 레시피가 있습니다</p>
        </div>

        <div className="max-w-[500px] mx-auto mb-7">
          <Input 
            value={inputValue} 
            onChange={handleInputChange} 
            onEnter={() => setSearchQuery(inputValue)}
            placeholder="검색어 입력 후 엔터를 눌러주세요" 
            icon="🔍" 
          />
        </div>

        <div className="mb-5">
          <RecipeFilterBar filters={filters} onFilterChange={handleFilterChange} isOpen={isFilterOpen} onToggle={() => setIsFilterOpen(!isFilterOpen)} />
        </div>

        <div className="flex justify-between items-center mb-4">
          <p className="m-0 text-[13px] text-[#9a7a55] font-semibold">총 {totalElements}건</p>
          {hasActiveFilters && (
            <button onClick={handleResetFilters} className="bg-transparent border-none text-[#5c3d1e] text-[12px] font-bold cursor-pointer py-1 px-2">
              ✕ 필터 초기화
            </button>
          )}
        </div>

        {/* 그리드 영역 */}
        <div className="min-h-[400px] relative mb-10">
          {isLoading ? (
            <div className="text-center py-20 text-[#8B7355]">데이터 로딩 중...</div>
          ) : isError ? (
            <div className="text-center py-20 text-[#d32f2f]">데이터를 불러올 수 없습니다.</div>
          ) : recipes.length === 0 ? (
            <div className="text-center py-20 text-[#9a7a55]">검색 결과가 없습니다.</div>
          ) : (
            <>
              <div
                className="grid gap-3 md:gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3"
                style={{ pointerEvents: isNavigatingToDetail ? 'none' : 'auto' }}
              >
                {recipes.map((recipe: any) => (
                  <RecipeCard key={recipe.recipeId} recipe={recipe} onClick={handleRecipeClick} />
                ))}
              </div>

              <div ref={observerTarget} className="py-10 text-center">
                {isFetchingNextPage ? (
                  <p className="text-[#8B7355] text-[14px]">더 불러오는 중...</p>
                ) : hasNextPage ? (
                  <p className="text-[#d5c8ba] text-[14px]">스크롤을 내리면 더 많은 레시피가 나타납니다.</p>
                ) : (
                  recipes.length > 0 && <p className="text-[#d5c8ba] text-[14px]">모든 레시피를 다 불러왔습니다.</p>
                )}
              </div>
            </>
          )}
        </div>

        {/* 상단 이동 버튼 */}
        <button
          onClick={scrollToTop}
          className={`fixed bottom-6 right-4 md:bottom-10 md:right-10 w-[48px] h-[48px] md:w-[56px] md:h-[56px] rounded-full text-white border-none cursor-pointer flex items-center justify-center text-[20px] md:text-[24px] z-[1000] transition-all duration-300 shadow-[0_4px_16px_rgba(139,115,85,0.3)] hover:-translate-y-[5px] hover:shadow-[0_6px_20px_rgba(139,115,85,0.4)] ${showScrollTop ? 'opacity-100 visible translate-y-0' : 'opacity-0 invisible translate-y-5'}`}
          style={{ background: 'linear-gradient(135deg, #C4956A, #a07040)' }}
        >
          ↑
        </button>
      </main>
    </div>
  );
};

export default RecipesPage;

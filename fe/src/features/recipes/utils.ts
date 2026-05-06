import type { Recipe, RecipeFilters } from './types';
import { FILTER_ALL } from './types';

// ─────────────────────────────────────────────────────────────────────────────
// 레시피 필터링 유틸리티
// 추후 백엔드 연동 시 이 함수들을 API 호출로 교체합니다.
// ─────────────────────────────────────────────────────────────────────────────

/**
 * 검색어와 필터 조건으로 레시피를 필터링합니다.
 * 추후: GET /api/recipes?q=검색어&category_type=발효주&... 로 교체
 */
export function filterRecipes(
  recipes: Recipe[],
  searchQuery: string,
  filters: RecipeFilters,
): Recipe[] {
  return recipes.filter((recipe) => {
    // ── 텍스트 검색 (title, ingredient_names, source_name, trs_text)
    if (searchQuery.trim()) {
      const q = searchQuery.trim().toLowerCase();
      const matchTitle = recipe.title.toLowerCase().includes(q);
      const matchIngredients = recipe.search_meta.ingredient_names.some((ing) =>
        ing.toLowerCase().includes(q)
      );
      const matchSource = recipe.literatureTitles.some((lit: any) => {
        const title = typeof lit === 'object' ? (lit.title || lit.name || '') : lit;
        return title.toLowerCase().includes(q);
      });
      const matchText = recipe.raw_text.trs_text.toLowerCase().includes(q);
      if (!matchTitle && !matchIngredients && !matchSource && !matchText) return false;
    }

    // ── 계절 필터
    if (!filters.season.includes(FILTER_ALL) && (!recipe.season || !filters.season.includes(recipe.season))) {
      return false;
    }
    
    // ── 주종 필터
    if (!filters.category_type.includes(FILTER_ALL) && 
      !filters.category_type.includes(recipe.search_meta.facets.category_type)) {
      return false;
    }
    
    // ── 제조 방식 필터
    if (!filters.category_grain.includes(FILTER_ALL) && 
      !filters.category_grain.includes(recipe.search_meta.facets.category_grain)) {
      return false;
    }
    
    // ── 담금 방식 필터
    if (!filters.category_mash.includes(FILTER_ALL) && 
      !filters.category_mash.includes(recipe.search_meta.facets.category_mash)) {
      return false;
    }
    
    // ── 문헌 출처 필터 (단일 선택)
    if (filters.source_name !== FILTER_ALL) {
      const hasMatch = recipe.literatureTitles.some((lit: any) => {
        const title = typeof lit === 'object' ? (lit.title || lit.name || '') : lit;
        return title === filters.source_name;
      });
      if (!hasMatch) return false;
    }

    return true;
  });
}

/**
 * 페이지네이션 슬라이싱
 * 추후: API 요청 시 page, pageSize 파라미터로 교체
 */
export function paginateRecipes<T>(items: T[], page: number, pageSize: number): T[] {
  return items.slice((page - 1) * pageSize, page * pageSize);
}

export function getTotalPages(total: number, pageSize: number): number {
  return Math.max(1, Math.ceil(total / pageSize));
}

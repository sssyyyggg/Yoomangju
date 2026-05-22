import { useQuery, useInfiniteQuery, keepPreviousData } from "@tanstack/react-query";
import { recipesApi } from "../api";
import type { RecipeSearchCondition, Pageable } from "../types";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";

/**
 * 전체 전통주 레시피 목록 조회 훅
 */
export const useRecipes = () => {
  return useQuery({
    queryKey: QUERY_KEYS.RECIPES.LIST(),
    queryFn: recipesApi.getRecipes,
  });
};

/**
 * 레시피 다중 필터 검색 훅
 */
export const useSearchRecipes = (condition: RecipeSearchCondition, pageable: Pageable) => {
  return useQuery({
    queryKey: QUERY_KEYS.RECIPES.SEARCH(condition, pageable),
    queryFn: () => recipesApi.searchRecipes(condition, pageable),
    placeholderData: keepPreviousData, // 페이지 전환 시 이전 데이터를 유지하여 레이아웃 튐 방지
  });
};

/**
 * 레시피 다중 필터 검색 훅 (무한 스크롤용)
 */
export const useInfiniteSearchRecipes = (condition: RecipeSearchCondition, size: number = 9) => {
  return useInfiniteQuery({
    queryKey: [...QUERY_KEYS.RECIPES.SEARCH(condition, { size }), 'infinite'],
    queryFn: ({ pageParam = 0 }) => recipesApi.searchRecipes(condition, { page: pageParam, size }),
    initialPageParam: 0,
    getNextPageParam: (lastPage) => {
      const meta = lastPage.data.meta;
      if (meta.currentPage < meta.totalPages - 1) {
        return meta.currentPage + 1; // 다음 페이지 번호 반환
      }
      return undefined; // 더 이상 페이지가 없으면 undefined 반환
    },
  });
};

/**
 * 레시피 상세 조회 훅
 */
export const useRecipeDetail = (recipeId: number) => {
  return useQuery({
    queryKey: QUERY_KEYS.RECIPES.DETAIL(recipeId),
    queryFn: () => recipesApi.getRecipeDetail(recipeId),
    enabled: !!recipeId,
  });
};

/**
 * 필터링용 전체 문헌 목록 조회 훅
 */
export const useLiteratures = () => {
  return useQuery({
    queryKey: QUERY_KEYS.RECIPES.LITERATURES(),
    queryFn: recipesApi.getLiteratures,
  });
};

/**
 * 레시피 군집(유사 레시피) 조회 훅
 */
export const useRecipeCluster = (recipeId: string | undefined) => {
  return useQuery({
    queryKey: QUERY_KEYS.RECIPES.CLUSTER(recipeId ?? ''),
    queryFn: () => recipesApi.getRecipeCluster(recipeId!),
    enabled: !!recipeId,
  });
};

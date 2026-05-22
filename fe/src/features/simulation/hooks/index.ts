import { useInfiniteQuery, useMutation, useQuery } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";
import { simulationApi } from "../api";
import type { RunSimulationRequest } from "../types";
export {
  ceilToTen,
  displayValue,
  getFeedbackPreview,
  getLiteratureTitleText,
  getProgressPhase,
  isMeaningfulText,
  roundToTen,
} from "./simulationDisplayUtils";

export const useSimulationRecipes = (keyword: string, enabled: boolean) => {
  const normalizedKeyword = keyword.trim();

  return useQuery({
    queryKey: QUERY_KEYS.SIMULATION.RECIPES(normalizedKeyword),
    queryFn: () => simulationApi.searchRecipes({ keyword: normalizedKeyword || undefined }),
    enabled,
  });
};

export const useInfiniteSimulationRecipes = (
  keyword: string,
  enabled: boolean,
  size: number = 9
) => {
  const normalizedKeyword = keyword.trim();

  return useInfiniteQuery({
    queryKey: [...QUERY_KEYS.SIMULATION.RECIPES(normalizedKeyword), "infinite", { size }],
    queryFn: ({ pageParam = 0 }) =>
      simulationApi.searchRecipes({
        keyword: normalizedKeyword || undefined,
        page: pageParam,
        size,
      }),
    enabled,
    initialPageParam: 0,
    getNextPageParam: (lastPage) => {
      const meta = lastPage.data.meta;

      if (meta.currentPage < meta.totalPages - 1) {
        return meta.currentPage + 1;
      }

      return undefined;
    },
  });
};

export const useSimulationRecipeSuggestions = (
  keyword: string,
  enabled: boolean,
  size: number = 8
) => {
  const normalizedKeyword = keyword.trim();

  return useQuery({
    queryKey: [...QUERY_KEYS.SIMULATION.RECIPES(normalizedKeyword), "suggestions", { size }],
    queryFn: () =>
      simulationApi.searchRecipes({
        keyword: normalizedKeyword || undefined,
        page: 0,
        size,
      }),
    enabled,
  });
};

export const useSimulationRecipeDetail = (recipeId: number | null) => {
  return useQuery({
    queryKey: QUERY_KEYS.SIMULATION.DETAIL(recipeId),
    queryFn: () => simulationApi.getRecipeDetail(recipeId as number),
    enabled: recipeId !== null,
  });
};

export const useRunSimulation = () => {
  return useMutation({
    mutationFn: (payload: RunSimulationRequest) => simulationApi.runSimulation(payload),
  });
};

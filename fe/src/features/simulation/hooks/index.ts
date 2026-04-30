import { useQuery } from "@tanstack/react-query";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";
import { simulationApi } from "../api";

export const useSimulationRecipes = (keyword: string, enabled: boolean) => {
  const normalizedKeyword = keyword.trim();

  return useQuery({
    queryKey: QUERY_KEYS.SIMULATION.RECIPES(normalizedKeyword),
    queryFn: () => simulationApi.searchRecipes({ keyword: normalizedKeyword || undefined }),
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

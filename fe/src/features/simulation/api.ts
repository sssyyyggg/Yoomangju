import { recipesApi } from "@/features/recipes/api";
import { api } from "@/shared/lib/axios";
import type { RecipeSearchParams, RunSimulationRequest, RunSimulationResponse } from "./types";

export const simulationApi = {
  searchRecipes: async (params: RecipeSearchParams = {}) => {
    const { page, size, sort, ...condition } = params;

    return recipesApi.searchRecipes(
      {
        ...condition,
        keyword: condition.keyword?.trim() || undefined,
      },
      {
        page: page ?? 0,
        size: size ?? 20,
        sort,
      }
    );
  },

  getRecipeDetail: recipesApi.getRecipeDetail,

  runSimulation: async (payload: RunSimulationRequest) => {
    const response = await api.post<RunSimulationResponse>("/api/simulations", payload, {
      timeout: 45000,
    });
    return response.data;
  },
};

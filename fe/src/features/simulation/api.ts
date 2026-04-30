import { api } from "@/shared/lib/axios";
import type {
  RecipeSearchParams,
  SimulationRecipeDetailResponse,
  SimulationRecipesResponse,
} from "./types";

export const simulationApi = {
  searchRecipes: async (params: RecipeSearchParams = {}) => {
    const response = await api.get<SimulationRecipesResponse>("/api/recipes/search", {
      params: {
        keyword: params.keyword?.trim() || undefined,
        categoryType: params.categoryType,
        categoryGrain: params.categoryGrain,
        categoryMash: params.categoryMash,
        season: params.season,
        literatureId: params.literatureId,
        page: params.page ?? 0,
        size: params.size ?? 20,
        sort: params.sort,
      },
    });

    return response.data;
  },

  getRecipeDetail: async (recipeId: number) => {
    const response = await api.get<SimulationRecipeDetailResponse>(`/api/recipes/${recipeId}`);
    return response.data;
  },
};

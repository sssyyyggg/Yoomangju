import { api } from "@/shared/lib/axios";
import type { 
  RecipeListResponse, 
  RecipeSearchCondition, 
  Pageable, 
  RecipeSearchResponse, 
  RecipeDetailResponse, 
  LiteratureListResponse,
  RecipeClusterResponse 
} from "./types";

export const recipesApi = {
  /**
   * 전체 전통주 레시피 목록 조회
   * GET /api/recipes
   */
  getRecipes: async () => {
    const response = await api.get<RecipeListResponse>("/api/recipes");
    return response.data;
  },

  /**
   * 레시피 다중 필터 검색
   * GET /api/recipes/search
   */
  searchRecipes: async (condition: RecipeSearchCondition, pageable: Pageable) => {
    const response = await api.get<RecipeSearchResponse>("/api/recipes/search", {
      params: {
        ...condition,
        ...pageable,
      },
    });
    return response.data;
  },

  /**
   * 레시피 상세 조회
   * GET /api/recipes/{recipeId}
   */
  getRecipeDetail: async (recipeId: number) => {
    const response = await api.get<RecipeDetailResponse>(`/api/recipes/${recipeId}`);
    return response.data;
  },

  /**
   * 필터링에 사용할 전체 문헌 목록 조회
   * GET /api/recipes/literatures
   */
  getLiteratures: async () => {
    const response = await api.get<LiteratureListResponse>("/api/recipes/literatures");
    return response.data;
  },

  /**
   * 특정 레시피의 군집 조회
   * GET /api/recipes/cluster/{recipe_id}
   */
  getRecipeCluster: async (recipeId: string) => {
    const response = await api.get<RecipeClusterResponse>(`/api/recipes/cluster/${recipeId}`);
    return response.data;
  },
};

import type {
  Ingredient,
  RecipeDetail,
  RecipeDetailResponse,
  RecipeListItem,
  RecipeSearchCondition,
  RecipeSearchResponse,
} from "@/features/recipes/types";

export type SimulationRecipeSummary = RecipeListItem;
export type SimulationRecipesResponse = RecipeSearchResponse;
export type SimulationRecipeDetail = RecipeDetail;
export type SimulationRecipeDetailResponse = RecipeDetailResponse;
export type RecipeSearchParams = RecipeSearchCondition & {
  page?: number;
  size?: number;
  sort?: string[];
};

export interface AdjustableIngredient extends Ingredient {
  baseAmount: number;
  currentAmount: number;
  minAmount: number;
  maxAmount: number;
}

export interface SimulationIngredientRequest {
  name: string;
  amount: number;
}

export interface RunSimulationRequest {
  recipeId: string;
  temperature: number;
  fermentationDays: number;
  ingredients: SimulationIngredientRequest[];
}

export interface TastePrediction {
  sweetness: string;
  acidity: string;
}

export interface SimulationResult {
  simulationStatus: string;
  estimatedAbv: string;
  tastePrediction: TastePrediction;
  expertFeedback: string;
}

export interface RunSimulationResponse {
  status: number;
  message: string;
  data: SimulationResult;
}

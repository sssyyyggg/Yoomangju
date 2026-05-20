import type {
  Ingredient,
  RecipeDetail,
  RecipeDetailResponse,
  RecipeListItem,
  RecipeSearchCondition,
  RecipeSearchResponse,
} from "@/features/recipes/types";
import type { SimulationCategoryGrain, SimulationResultStatus } from "./img_mapping_type";

export * from "./img_mapping_type";
export * from "./ingredient_img_mapping";
export * from "./mapping_type";
export * from "./simulation_ui_type";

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
  amount: number;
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
  title: string;
  source: string;
  categoryGrain: SimulationCategoryGrain | string;
  simulationStatus: SimulationResultStatus | string;
  estimatedAbv: string;
  tastePrediction: TastePrediction;
  expertFeedback: string;
  ttsAudioBase64: string;
}

export interface RunSimulationResponse {
  status: number;
  message: string;
  data: SimulationResult;
}

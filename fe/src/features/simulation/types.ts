export interface SimulationRecipeSummary {
  recipeId: number;
  mappingKey: string;
  title: string;
  categoryType: string | null;
  categoryGrain: string | null;
  categoryMash: string | null;
  season: string | null;
  literatureTitles: string[] | null;
}

export interface SimulationRecipeSearchMeta {
  totalElements: number;
  totalPages: number;
  currentPage: number;
  size: number;
}

export interface SimulationRecipesResponse {
  status: number;
  message: string;
  data: {
    data: SimulationRecipeSummary[];
    meta: SimulationRecipeSearchMeta;
  };
}

export interface SimulationIngredient {
  name: string;
  amount: number;
  unit: string;
  note: string;
}

export interface SimulationRecipeDetail {
  recipeId: number;
  mappingKey: string;
  title: string;
  categoryType: string | null;
  categoryGrain: string | null;
  categoryMash: string | null;
  season: string | null;
  era: string | null;
  country: string | null;
  region: string | null;
  literatureTitles: string[] | null;
  trsText: string;
  speed: string | null;
  ingredients: SimulationIngredient[];
}

export interface SimulationRecipeDetailResponse {
  status: number;
  message: string;
  data: SimulationRecipeDetail;
}

export interface AdjustableIngredient extends SimulationIngredient {
  baseAmount: number;
  currentAmount: number;
  minAmount: number;
  maxAmount: number;
}

export interface RecipeSearchParams {
  keyword?: string;
  categoryType?: string;
  categoryGrain?: string;
  categoryMash?: string;
  season?: string;
  literatureId?: number;
  page?: number;
  size?: number;
  sort?: string[];
}

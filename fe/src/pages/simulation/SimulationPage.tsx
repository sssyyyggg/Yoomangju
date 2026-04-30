import { useEffect, useMemo, useState } from "react";
import AppHeader from "@/shared/components/layout/AppHeader";
import {
  SimulationIngredientPanel,
  SimulationPreviewPanel,
  SimulationSidebar,
} from "@/features/simulation/components";
import {
  SIMULATION_INGREDIENT_MAX,
  SIMULATION_INGREDIENT_MIN,
} from "@/features/simulation/constants";
import {
  useSimulationRecipeDetail,
  useSimulationRecipes,
} from "@/features/simulation/hooks";
import type { AdjustableIngredient } from "@/features/simulation/types";

const SimulationPage = () => {
  const [keywordInput, setKeywordInput] = useState("");
  const [submittedKeyword, setSubmittedKeyword] = useState("");
  const [hasSearched, setHasSearched] = useState(false);
  const [selectedRecipeId, setSelectedRecipeId] = useState<number | null>(null);
  const [adjustableIngredients, setAdjustableIngredients] = useState<AdjustableIngredient[]>([]);

  const { data: recipeListResponse, isLoading: isRecipesLoading, isError: isRecipesError } =
    useSimulationRecipes(submittedKeyword, hasSearched && submittedKeyword.length > 0);
  const recipes = recipeListResponse?.data.data ?? [];

  const { data: recipeDetailResponse, isLoading: isRecipeDetailLoading } =
    useSimulationRecipeDetail(selectedRecipeId);
  const recipeDetail = recipeDetailResponse?.data ?? null;

  useEffect(() => {
    const nextIngredients =
      recipeDetail?.ingredients.map((ingredient) => ({
        ...ingredient,
        baseAmount: ingredient.amount,
        currentAmount: ingredient.amount,
        minAmount: SIMULATION_INGREDIENT_MIN,
        maxAmount: Math.max(SIMULATION_INGREDIENT_MAX, Math.ceil(ingredient.amount * 2)),
      })) ?? [];

    setAdjustableIngredients(nextIngredients);
  }, [recipeDetail]);

  const selectedRecipeTitle = useMemo(() => {
    return recipes.find((recipe) => recipe.recipeId === selectedRecipeId)?.title ?? "";
  }, [recipes, selectedRecipeId]);

  const handleSearchSubmit = () => {
    const normalizedKeyword = keywordInput.trim();

    setSelectedRecipeId(null);
    setAdjustableIngredients([]);

    if (!normalizedKeyword) {
      setHasSearched(false);
      setSubmittedKeyword("");
      return;
    }

    setSubmittedKeyword(normalizedKeyword);
    setHasSearched(true);
  };

  const handleIngredientAmountChange = (ingredientName: string, nextAmount: number) => {
    setAdjustableIngredients((current) =>
      current.map((ingredient) =>
        ingredient.name === ingredientName
          ? { ...ingredient, currentAmount: nextAmount }
          : ingredient
      )
    );
  };

  return (
    <div className="min-h-screen bg-[linear-gradient(180deg,#f8f3eb_0%,#f3ece0_100%)]">
      <AppHeader />
      <main className="mx-auto max-w-[1280px] px-5 py-8 md:px-8">
        <div className="grid gap-6 xl:grid-cols-[320px_minmax(0,1fr)]">
          <div className="space-y-5">
            <SimulationSidebar
              keyword={keywordInput}
              submittedKeyword={submittedKeyword}
              hasSearched={hasSearched}
              recipes={recipes}
              selectedRecipeId={selectedRecipeId}
              isLoading={isRecipesLoading}
              isError={isRecipesError}
              onKeywordChange={setKeywordInput}
              onSearchSubmit={handleSearchSubmit}
              onSelectRecipe={setSelectedRecipeId}
            />
            <SimulationIngredientPanel
              ingredients={adjustableIngredients}
              recipeDetail={recipeDetail}
              isLoading={isRecipeDetailLoading}
              onAmountChange={handleIngredientAmountChange}
            />
          </div>

          <div className="space-y-4">
            {selectedRecipeTitle ? (
              <div className="px-2 text-sm text-um-chocoBrown/70">
                선택된 레시피: <span className="font-semibold text-um-txtblack">{selectedRecipeTitle}</span>
              </div>
            ) : null}
            <SimulationPreviewPanel />
          </div>
        </div>
      </main>
    </div>
  );
};

export default SimulationPage;

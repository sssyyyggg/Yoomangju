import { useMemo, useState } from "react";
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
  useRunSimulation,
  useSimulationRecipeDetail,
  useSimulationRecipes,
} from "@/features/simulation/hooks";
import type { AdjustableIngredient } from "@/features/simulation/types";

const SimulationPage = () => {
  const [keywordInput, setKeywordInput] = useState("");
  const [submittedKeyword, setSubmittedKeyword] = useState("");
  const [hasSearched, setHasSearched] = useState(false);
  const [selectedRecipeId, setSelectedRecipeId] = useState<number | null>(null);
  const [ingredientAmountOverrides, setIngredientAmountOverrides] = useState<
    Record<string, number>
  >({});
  const [temperature, setTemperature] = useState(20);
  const [fermentationDays, setFermentationDays] = useState(14);

  const {
    data: recipeListResponse,
    isLoading: isRecipesLoading,
    isError: isRecipesError,
  } = useSimulationRecipes(submittedKeyword, hasSearched && submittedKeyword.length > 0);
  const recipes = useMemo(() => recipeListResponse?.data.data ?? [], [recipeListResponse]);

  const { data: recipeDetailResponse, isLoading: isRecipeDetailLoading } =
    useSimulationRecipeDetail(selectedRecipeId);
  const recipeDetail = recipeDetailResponse?.data ?? null;
  const runSimulationMutation = useRunSimulation();
  const {
    data: simulationResponse,
    isPending: isSimulationPending,
    isError: isSimulationError,
    mutate: runSimulation,
    reset: resetSimulation,
  } = runSimulationMutation;

  const adjustableIngredients = useMemo<AdjustableIngredient[]>(() => {
    return (
      recipeDetail?.ingredients.map((ingredient) => ({
        ...ingredient,
        baseAmount: ingredient.amount,
        currentAmount: ingredientAmountOverrides[ingredient.name] ?? ingredient.amount,
        minAmount: SIMULATION_INGREDIENT_MIN,
        maxAmount: Math.max(SIMULATION_INGREDIENT_MAX, Math.ceil(ingredient.amount * 2)),
      })) ?? []
    );
  }, [ingredientAmountOverrides, recipeDetail]);

  const selectedRecipeTitle = useMemo(() => {
    return recipes.find((recipe) => recipe.recipeId === selectedRecipeId)?.title ?? "";
  }, [recipes, selectedRecipeId]);

  const handleSearchSubmit = () => {
    const normalizedKeyword = keywordInput.trim();

    setSelectedRecipeId(null);
    setIngredientAmountOverrides({});
    resetSimulation();

    if (!normalizedKeyword) {
      setHasSearched(false);
      setSubmittedKeyword("");
      return;
    }

    setSubmittedKeyword(normalizedKeyword);
    setHasSearched(true);
  };

  const handleIngredientAmountChange = (ingredientName: string, nextAmount: number) => {
    setIngredientAmountOverrides((current) => ({
      ...current,
      [ingredientName]: nextAmount,
    }));
    resetSimulation();
  };

  const handleRecipeSelect = (recipeId: number) => {
    setSelectedRecipeId(recipeId);
    setIngredientAmountOverrides({});
    resetSimulation();
  };

  const handleRunSimulation = () => {
    if (!recipeDetail || adjustableIngredients.length === 0) {
      return;
    }

    runSimulation({
      recipeId: String(recipeDetail.mappingKey),
      temperature,
      fermentationDays,
      ingredients: adjustableIngredients.map((ingredient) => ({
        name: ingredient.name,
        amount: ingredient.currentAmount,
      })),
    });
  };

  return (
    <div className="min-h-screen bg-[linear-gradient(180deg,#f8f3eb_0%,#f3ece0_100%)]">
      <AppHeader />
      <main className="mx-auto max-w-7xl px-5 py-8 md:px-8">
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
              onSelectRecipe={handleRecipeSelect}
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
                선택된 레시피:{" "}
                <span className="font-semibold text-um-txtblack">{selectedRecipeTitle}</span>
              </div>
            ) : null}
            <SimulationPreviewPanel
              temperature={temperature}
              fermentationDays={fermentationDays}
              result={simulationResponse?.data ?? null}
              isReady={Boolean(recipeDetail && adjustableIngredients.length > 0)}
              isPending={isSimulationPending}
              isError={isSimulationError}
              onTemperatureChange={(value) => {
                setTemperature(value);
                resetSimulation();
              }}
              onFermentationDaysChange={(value) => {
                setFermentationDays(value);
                resetSimulation();
              }}
              onRunSimulation={handleRunSimulation}
            />
          </div>
        </div>
      </main>
    </div>
  );
};

export default SimulationPage;

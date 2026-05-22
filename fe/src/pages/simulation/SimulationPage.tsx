import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import AppHeader from "@/shared/components/layout/AppHeader";
import simulationBackgroundImage from "@/assets/images/simulation/simulation_background_img.webp";
import {
  SIMULATION_INGREDIENT_MAX,
  SIMULATION_INGREDIENT_MIN,
} from "@/features/simulation/constants";
import {
  ResultRevealModal,
  StepFourSimulation,
  StepOneRecipeSelect,
  StepProgressBar,
  StepThreeConditions,
  StepTwoIngredients,
} from "@/features/simulation/components";
import {
  ceilToTen,
  getProgressPhase,
  roundToTen,
  useRunSimulation,
  useInfiniteSimulationRecipes,
  useSimulationRecipeSuggestions,
  useSimulationRecipeDetail,
} from "@/features/simulation/hooks";
import {
  getIngredientImageSrc,
  getSimulationIngredientImageKey,
  getSimulationResultImageSrc,
  type AdjustableIngredient,
  type SimulationRecipeSummary,
  type SimulationStep,
} from "@/features/simulation/types";

const SIMULATION_PROGRESS_DURATION_MS = 35_000;
const SIMULATION_PROGRESS_PENDING_MAX = 95;
const SIMULATION_PROGRESS_INTERVAL_MS = 250;
const SIMULATION_RECIPE_PAGE_SIZE = 9;
const SIMULATION_RECIPE_SUGGESTION_SIZE = 8;

const SimulationPage = () => {
  const [step, setStep] = useState<SimulationStep>(1);
  const [keywordInput, setKeywordInput] = useState("");
  const [submittedKeyword, setSubmittedKeyword] = useState("");
  const [hasSearched, setHasSearched] = useState(false);
  const [selectedRecipe, setSelectedRecipe] = useState<SimulationRecipeSummary | null>(null);
  const [ingredientAmountOverrides, setIngredientAmountOverrides] = useState<
    Record<string, number>
  >({});
  const [temperature, setTemperature] = useState(20);
  const [fermentationDays, setFermentationDays] = useState(14);
  const [progress, setProgress] = useState(0);
  const [isFermenting, setIsFermenting] = useState(false);
  const [isResultCardOpen, setIsResultCardOpen] = useState(false);
  const [isResultRevealed, setIsResultRevealed] = useState(false);
  const progressStartedAtRef = useRef<number | null>(null);

  const {
    data: recipeListResponse,
    isLoading: isRecipesLoading,
    isError: isRecipesError,
    fetchNextPage: fetchNextRecipePage,
    hasNextPage: hasNextRecipePage,
    isFetchingNextPage: isFetchingNextRecipePage,
  } = useInfiniteSimulationRecipes(
    submittedKeyword,
    hasSearched && submittedKeyword.length > 0,
    SIMULATION_RECIPE_PAGE_SIZE
  );

  const recipes = useMemo(
    () => recipeListResponse?.pages.flatMap((page) => page.data.data) ?? [],
    [recipeListResponse]
  );

  const { data: suggestionResponse, isLoading: isSuggestionsLoading } =
    useSimulationRecipeSuggestions(
      keywordInput,
      keywordInput.trim().length > 0,
      SIMULATION_RECIPE_SUGGESTION_SIZE
    );
  const recipeSuggestions = useMemo(
    () => suggestionResponse?.data?.data ?? [],
    [suggestionResponse]
  );

  const { data: recipeDetailResponse, isLoading: isRecipeDetailLoading } =
    useSimulationRecipeDetail(selectedRecipe?.recipeId ?? null);
  const recipeDetail = recipeDetailResponse?.data ?? null;

  const {
    data: simulationResponse,
    isPending: isSimulationPending,
    mutate: runSimulation,
    reset: resetSimulation,
  } = useRunSimulation();

  const simulationResult = simulationResponse?.data ?? null;
  const resultImageSrc = simulationResult ? getSimulationResultImageSrc(simulationResult) : null;

  const adjustableIngredients = useMemo<AdjustableIngredient[]>(() => {
    return (
      recipeDetail?.ingredients.map((ingredient) => {
        const ingredientAmount = ingredient.amount ?? 0;
        const baseAmount = roundToTen(ingredientAmount);

        return {
          ...ingredient,
          amount: ingredientAmount,
          unit: ingredient.unit || "g",
          baseAmount,
          currentAmount: ingredientAmountOverrides[ingredient.name] ?? baseAmount,
          minAmount: SIMULATION_INGREDIENT_MIN,
          maxAmount: ceilToTen(Math.max(SIMULATION_INGREDIENT_MAX, ingredientAmount * 2)),
        };
      }) ?? []
    );
  }, [ingredientAmountOverrides, recipeDetail]);

  const motionIngredients = useMemo(
    () =>
      adjustableIngredients.map((ingredient) => ({
        name: ingredient.name,
        imageSrc: getIngredientImageSrc(getSimulationIngredientImageKey(ingredient.name)),
      })),
    [adjustableIngredients]
  );

  const canMoveToConditions = Boolean(recipeDetail && adjustableIngredients.length > 0);
  const canRunSimulation = canMoveToConditions && !isSimulationPending && !isFermenting;

  useEffect(() => {
    if (!isFermenting) {
      progressStartedAtRef.current = null;
      return;
    }

    progressStartedAtRef.current = Date.now();

    const timerId = window.setInterval(() => {
      if (simulationResult) {
        setProgress(100);
        return;
      }

      const startedAt = progressStartedAtRef.current ?? Date.now();
      const elapsedMs = Date.now() - startedAt;
      const pendingProgress = Math.min(
        SIMULATION_PROGRESS_PENDING_MAX,
        Math.floor((elapsedMs / SIMULATION_PROGRESS_DURATION_MS) * SIMULATION_PROGRESS_PENDING_MAX)
      );

      setProgress(pendingProgress);
    }, SIMULATION_PROGRESS_INTERVAL_MS);

    return () => window.clearInterval(timerId);
  }, [isFermenting, simulationResult]);

  useEffect(() => {
    if (!isFermenting || !simulationResult || progress < 100) {
      return;
    }

    const revealTimerId = window.setTimeout(() => {
      setIsFermenting(false);
      setIsResultCardOpen(true);
    }, 450);

    return () => window.clearTimeout(revealTimerId);
  }, [isFermenting, progress, simulationResult]);

  const resetResultState = () => {
    resetSimulation();
    setProgress(0);
    setIsFermenting(false);
    setIsResultCardOpen(false);
    setIsResultRevealed(false);
  };

  const handleSearchSubmit = () => {
    const normalizedKeyword = keywordInput.trim();

    setSelectedRecipe(null);
    setIngredientAmountOverrides({});
    resetResultState();

    if (!normalizedKeyword) {
      setHasSearched(false);
      setSubmittedKeyword("");
      setStep(1);
      return;
    }

    setSubmittedKeyword(normalizedKeyword);
    setHasSearched(true);
    setStep(1);
  };

  const handleRecipeSelect = (recipe: SimulationRecipeSummary) => {
    setSelectedRecipe(recipe);
    setIngredientAmountOverrides({});
    resetResultState();
  };

  const handleSuggestionSelect = (recipe: SimulationRecipeSummary) => {
    setKeywordInput(recipe.title);
    setSubmittedKeyword(recipe.title);
    setHasSearched(true);
    setStep(1);
    setSelectedRecipe(null);
    setIngredientAmountOverrides({});
    resetResultState();
  };

  const handleIngredientAmountChange = (ingredientName: string, nextAmount: number) => {
    setIngredientAmountOverrides((current) => ({
      ...current,
      [ingredientName]: roundToTen(nextAmount),
    }));
    resetResultState();
  };

  const handleRunSimulation = () => {
    if (!recipeDetail) {
      return;
    }

    resetSimulation();
    setStep(4);
    setProgress(0);
    setIsFermenting(true);
    setIsResultCardOpen(false);
    setIsResultRevealed(false);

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

  const handleRevealResult = () => {
    setIsResultCardOpen(false);
    setIsResultRevealed(true);
  };

  const resetFlow = () => {
    setStep(1);
    setKeywordInput("");
    setSubmittedKeyword("");
    setHasSearched(false);
    setSelectedRecipe(null);
    setIngredientAmountOverrides({});
    resetResultState();
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#f5ead7] text-[#2f2418]">
      <img
        src={simulationBackgroundImage}
        alt=""
        className="pointer-events-none fixed inset-0 -z-10 h-full w-full object-cover opacity-30"
      />
      <div className="pointer-events-none fixed inset-0 -z-10 bg-[radial-gradient(circle_at_top,#fff8e8_0%,rgba(255,248,232,0.86)_42%,rgba(227,202,160,0.62)_100%)]" />
      <AppHeader />

      <main className="mx-auto max-w-6xl px-3 py-4 md:px-7">
        <section
          className="overflow-hidden rounded-2xl border border-[#d7be96]/85 bg-[#fff8e9]/92 bg-[image:var(--simulation-background-image)] bg-cover bg-center p-4 shadow-[0_24px_70px_rgba(94,65,35,0.14)] backdrop-blur md:p-7"
          style={
            {
              "--simulation-background-image": `url(${simulationBackgroundImage})`,
            } as CSSProperties
          }
        >
          <StepProgressBar currentStep={step} onStepChange={setStep} />

          <div className="mt-7">
            {step === 1 ? (
              <StepOneRecipeSelect
                keywordInput={keywordInput}
                selectedRecipe={selectedRecipe}
                recipes={recipes}
                recipeSuggestions={recipeSuggestions}
                isRecipesLoading={isRecipesLoading}
                isRecipesError={isRecipesError}
                isSuggestionsLoading={isSuggestionsLoading}
                hasSearched={hasSearched}
                hasNextRecipePage={hasNextRecipePage}
                isFetchingNextRecipePage={isFetchingNextRecipePage}
                onKeywordChange={setKeywordInput}
                onSearchSubmit={handleSearchSubmit}
                onSuggestionSelect={handleSuggestionSelect}
                onRecipeSelect={handleRecipeSelect}
                onLoadMoreRecipes={fetchNextRecipePage}
                onNext={() => setStep(2)}
              />
            ) : null}

            {step === 2 ? (
              <StepTwoIngredients
                selectedRecipe={selectedRecipe}
                recipeTitle={recipeDetail?.title ?? selectedRecipe?.title ?? null}
                ingredients={adjustableIngredients}
                isRecipeDetailLoading={isRecipeDetailLoading}
                canMoveToConditions={canMoveToConditions}
                onAmountChange={handleIngredientAmountChange}
                onBack={() => setStep(1)}
                onNext={() => setStep(3)}
              />
            ) : null}

            {step === 3 ? (
              <StepThreeConditions
                temperature={temperature}
                fermentationDays={fermentationDays}
                canMoveToConditions={canMoveToConditions}
                onTemperatureChange={(value) => {
                  setTemperature(value);
                  resetResultState();
                }}
                onFermentationDaysChange={(value) => {
                  setFermentationDays(value);
                  resetResultState();
                }}
                onBack={() => setStep(2)}
                onNext={() => setStep(4)}
              />
            ) : null}

            {step === 4 ? (
              <StepFourSimulation
                selectedRecipe={selectedRecipe}
                ingredientCount={adjustableIngredients.length}
                motionIngredients={motionIngredients}
                temperature={temperature}
                fermentationDays={fermentationDays}
                progress={progress}
                phase={getProgressPhase(progress)}
                isFermenting={isFermenting}
                isSimulationPending={isSimulationPending}
                canRunSimulation={canRunSimulation}
                isResultRevealed={isResultRevealed}
                resultImageSrc={resultImageSrc}
                title={simulationResult?.title}
                status={simulationResult?.simulationStatus}
                estimatedAbv={simulationResult?.estimatedAbv}
                sweetness={simulationResult?.tastePrediction?.sweetness}
                acidity={simulationResult?.tastePrediction?.acidity}
                expertFeedback={simulationResult?.expertFeedback}
                ttsAudioBase64={simulationResult?.ttsAudioBase64}
                onBack={() => setStep(3)}
                onRunSimulation={handleRunSimulation}
                onReset={resetFlow}
              />
            ) : null}
          </div>
        </section>
      </main>

      {isResultCardOpen && simulationResult ? (
        <ResultRevealModal
          resultImageSrc={resultImageSrc}
          result={simulationResult}
          onClose={() => setIsResultCardOpen(false)}
          onConfirm={handleRevealResult}
        />
      ) : null}
    </div>
  );
};

export default SimulationPage;

import type { SimulationRecipeSummary } from "../types";
import SimulationRecipeCard from "./SimulationRecipeCard";

interface SimulationRecipeResultsProps {
  recipes: SimulationRecipeSummary[];
  selectedRecipeId: number | null;
  isLoading: boolean;
  isError: boolean;
  hasSearched: boolean;
  submittedKeyword: string;
  onSelect: (recipeId: number) => void;
}

const getEmptyMessage = (
  hasSearched: boolean,
  submittedKeyword: string,
  isError: boolean
) => {
  if (isError) {
    return "레시피를 불러오지 못했습니다.";
  }

  if (hasSearched && submittedKeyword) {
    return "검색된 레시피가 없습니다.";
  }

  return "발효할 레시피를 검색해보세요.";
};

const SimulationRecipeResults = ({
  recipes,
  selectedRecipeId,
  isLoading,
  isError,
  hasSearched,
  submittedKeyword,
  onSelect,
}: SimulationRecipeResultsProps) => {
  if (isLoading) {
    return (
      <div className="rounded-2xl border border-dashed border-um-powderPetal bg-white/70 px-4 py-10 text-center text-sm text-um-lilacAsh">
        레시피를 불러오는 중입니다...
      </div>
    );
  }

  if (recipes.length === 0 || isError) {
    return (
      <div className="rounded-2xl border border-dashed border-um-powderPetal bg-white/70 px-4 py-10 text-center text-sm text-um-lilacAsh">
        {getEmptyMessage(hasSearched, submittedKeyword, isError)}
      </div>
    );
  }

  const visibleRecipes =
    selectedRecipeId === null
      ? recipes
      : recipes.filter((recipe) => recipe.recipeId === selectedRecipeId);

  return (
    <div className="space-y-2.5">
      {selectedRecipeId !== null ? (
        <p className="pb-1 text-xs text-um-chocoBrown/70">
          선택한 레시피가 고정되었습니다. 다른 레시피를 보려면 다시 검색하세요.
        </p>
      ) : null}
      {visibleRecipes.map((recipe) => (
        <SimulationRecipeCard
          key={recipe.recipeId}
          recipe={recipe}
          isSelected={selectedRecipeId === recipe.recipeId}
          onSelect={onSelect}
        />
      ))}
    </div>
  );
};

export default SimulationRecipeResults;

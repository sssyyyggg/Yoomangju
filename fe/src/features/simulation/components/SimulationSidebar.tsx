import { BookOpenText, Search } from "lucide-react";
import type { SimulationRecipeSummary } from "../types";
import SimulationRecipeResults from "./SimulationRecipeResults";
import SimulationSearchInput from "./SimulationSearchInput";

interface SimulationSidebarProps {
  keyword: string;
  submittedKeyword: string;
  hasSearched: boolean;
  recipes: SimulationRecipeSummary[];
  selectedRecipeId: number | null;
  isLoading: boolean;
  isError: boolean;
  onKeywordChange: (value: string) => void;
  onSearchSubmit: () => void;
  onSelectRecipe: (recipeId: number) => void;
}

const SimulationSidebar = ({
  keyword,
  submittedKeyword,
  hasSearched,
  recipes,
  selectedRecipeId,
  isLoading,
  isError,
  onKeywordChange,
  onSearchSubmit,
  onSelectRecipe,
}: SimulationSidebarProps) => {
  return (
    <section className="rounded-[28px] bg-white/85 p-4 shadow-[0_14px_40px_rgba(67,40,24,0.08)] backdrop-blur">
      <p className="mb-4 flex items-center gap-2 border-b border-um-graymorn pb-3 font-gowun text-2xl text-um-txtblack">
        <BookOpenText className="size-7 text-um-lilacAsh" strokeWidth={1.6} />
        발효 시뮬레이션
      </p>

      <div className="mb-3 flex items-center gap-2 border-b border-um-graymorn/80 pb-2 text-lg font-gowun text-um-txtblack">
        <Search className="size-5 text-um-lilacAsh" strokeWidth={1.8} />
        <p>레시피 조회</p>
      </div>

      <SimulationSearchInput value={keyword} onChange={onKeywordChange} onSubmit={onSearchSubmit} />

      <div className="mt-3 max-h-52 space-y-3 overflow-y-auto pr-1">
        <SimulationRecipeResults
          recipes={recipes}
          selectedRecipeId={selectedRecipeId}
          isLoading={isLoading}
          isError={isError}
          hasSearched={hasSearched}
          submittedKeyword={submittedKeyword}
          onSelect={onSelectRecipe}
        />
      </div>
    </section>
  );
};

export default SimulationSidebar;

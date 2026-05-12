import { CheckCircle2, ChevronRight, Search } from "lucide-react";
import type { SimulationRecipeSummary } from "@/features/simulation/types";
import { BROWN_CTA_CLASS } from "@/features/simulation/constants";
import { getLiteratureTitleText, isMeaningfulText } from "@/features/simulation/hooks";
import EmptyPanel from "./EmptyPanel";
import StepTitle from "./StepTitle";

type StepOneRecipeSelectProps = {
  keywordInput: string;
  selectedRecipe: SimulationRecipeSummary | null;
  recipes: SimulationRecipeSummary[];
  isRecipesLoading: boolean;
  isRecipesError: boolean;
  hasSearched: boolean;
  onKeywordChange: (value: string) => void;
  onSearchSubmit: () => void;
  onRecipeSelect: (recipe: SimulationRecipeSummary) => void;
  onNext: () => void;
};

const StepOneRecipeSelect = ({
  keywordInput,
  selectedRecipe,
  recipes,
  isRecipesLoading,
  isRecipesError,
  hasSearched,
  onKeywordChange,
  onSearchSubmit,
  onRecipeSelect,
  onNext,
}: StepOneRecipeSelectProps) => (
  <div className="mx-auto flex h-[calc(100vh-232px)] min-h-135 max-w-5xl flex-col md:h-[calc(100vh-238px)]">
    <div className="shrink-0">
      <StepTitle stepLabel="1. 레시피 선택" description="시뮬레이션할 레시피를 선택해주세요." />

      <div className="mt-5 flex flex-col gap-3 rounded-2xl border border-[#dcc49e] bg-[#fffaf0]/30 p-3 shadow-[0_12px_28px_rgba(94,65,35,0.08)] sm:flex-row">
        <div className="flex min-h-12 flex-1 items-center gap-3 rounded-lg bg-white/70 px-4 shadow-[inset_0_1px_4px_rgba(0,0,0,0.08)]">
          <Search className="size-5 text-[#9a7a4a]" />
          <input
            type="text"
            value={keywordInput}
            onChange={(event) => onKeywordChange(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                onSearchSubmit();
              }
            }}
            placeholder="레시피 이름이나 재료를 검색해보세요"
            className="h-12 w-full bg-transparent text-sm rounded-lg font-semibold text-[#2f2418] outline-none placeholder:text-[#aa9270]"
          />
        </div>
        <button type="button" onClick={onSearchSubmit} className={`${BROWN_CTA_CLASS} h-12 px-6`}>
          조회
        </button>
      </div>
    </div>

    <div className="simulation-recipe-results-scroll mt-4 min-h-0 flex-1 overflow-y-auto pr-1">
      <div className="grid gap-2.5 md:grid-cols-2 xl:grid-cols-3">
        {isRecipesLoading ? <EmptyPanel text="레시피를 찾고 있어요." /> : null}
        {isRecipesError ? <EmptyPanel text="레시피 조회에 실패했습니다." /> : null}
        {!isRecipesLoading && !isRecipesError && hasSearched && recipes.length === 0 ? (
          <EmptyPanel text="검색 결과가 없습니다." />
        ) : null}
        {!hasSearched ? <EmptyPanel text="검색어를 입력하면 레시피 목록이 표시됩니다." /> : null}

        {recipes.map((recipe) => {
          const isSelected = selectedRecipe?.recipeId === recipe.recipeId;
          const categoryBadges = [recipe.categoryType, recipe.categoryGrain, recipe.categoryMash]
            .filter(isMeaningfulText)
            .map(String);
          const literatureTitleText = getLiteratureTitleText(recipe.literatureTitles);

          return (
            <button
              key={recipe.recipeId}
              type="button"
              onClick={() => onRecipeSelect(recipe)}
              className={[
                "relative overflow-hidden rounded-2xl border p-4 text-left transition  bg-[#fffaf0]/60",
                "min-h-38",
                isSelected
                  ? "border-[#d9a034] shadow-[0_12px_26px_rgba(191,133,32,0.18)]"
                  : "border-[#dcc49e] hover:border-[#c8932f]",
              ].join(" ")}
            >
              {/* <img
                src={simulationBackgroundImage1}
                alt=""
                aria-hidden="true"
                className="absolute inset-0 h-full w-full object-cover"
              />

              <div
                className={[
                  "absolute inset-0",
                  // isSelected ? "bg-[#fff2cc]/35" : "bg-[#fffdf5]/80",
                ].join(" ")}
              /> */}

              <div className="relative z-10">
                <div className="flex items-start justify-between gap-3">
                  <p className="font-gowun text-xl font-bold leading-tight text-[#2f2418]">
                    {recipe.title}
                  </p>

                  {isSelected ? <CheckCircle2 className="size-5 shrink-0 text-[#c8932f]" /> : null}
                </div>

                {categoryBadges.length > 0 ? (
                  <div className="mt-1 flex flex-wrap gap-1.5 text-[11px] font-semibold text-[#76552b]">
                    {categoryBadges.map((badge) => (
                      <span key={badge} className="rounded-full bg-white/80 px-2.5 py-0.5">
                        {badge}
                      </span>
                    ))}
                  </div>
                ) : null}

                <div className="mt-3 rounded-lg bg-white/70 px-3 py-2">
                  <p className="text-[10px] font-bold text-[#9b7a4d]">문헌</p>
                  <p className="mt-0.5 line-clamp-2 text-xs font-semibold leading-5 text-[#5d3e1d]">
                    {literatureTitleText}
                  </p>
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </div>

    <div className="mt-4 flex shrink-0 justify-center border-t border-[#dcc49e]/70 pt-4">
      <button
        type="button"
        disabled={!selectedRecipe}
        onClick={onNext}
        className={`${BROWN_CTA_CLASS} h-12 min-w-56 disabled:cursor-not-allowed disabled:bg-[#b9a88c]`}
      >
        다음 단계로
        <ChevronRight className="size-4" />
      </button>
    </div>
  </div>
);

export default StepOneRecipeSelect;

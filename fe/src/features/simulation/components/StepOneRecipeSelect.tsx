import { useEffect, useMemo, useRef, useState } from "react";
import { CheckCircle2, ChevronRight, Loader2, Search } from "lucide-react";
import { BROWN_CTA_CLASS } from "@/features/simulation/constants";
import { getLiteratureTitleText, isMeaningfulText } from "@/features/simulation/hooks";
import type { SimulationRecipeSummary } from "@/features/simulation/types";
import EmptyPanel from "./EmptyPanel";
import StepTitle from "./StepTitle";

type StepOneRecipeSelectProps = {
  keywordInput: string;
  selectedRecipe: SimulationRecipeSummary | null;
  recipes: SimulationRecipeSummary[];
  recipeSuggestions: SimulationRecipeSummary[];
  isRecipesLoading: boolean;
  isRecipesError: boolean;
  isSuggestionsLoading: boolean;
  hasSearched: boolean;
  hasNextRecipePage?: boolean;
  isFetchingNextRecipePage: boolean;
  onKeywordChange: (value: string) => void;
  onSearchSubmit: () => void;
  onSuggestionSelect: (recipe: SimulationRecipeSummary) => void;
  onRecipeSelect: (recipe: SimulationRecipeSummary) => void;
  onLoadMoreRecipes: () => void;
  onNext: () => void;
};

const StepOneRecipeSelect = ({
  keywordInput,
  selectedRecipe,
  recipes,
  recipeSuggestions,
  isRecipesLoading,
  isRecipesError,
  isSuggestionsLoading,
  hasSearched,
  hasNextRecipePage,
  isFetchingNextRecipePage,
  onKeywordChange,
  onSearchSubmit,
  onSuggestionSelect,
  onRecipeSelect,
  onLoadMoreRecipes,
  onNext,
}: StepOneRecipeSelectProps) => {
  const [showSuggestions, setShowSuggestions] = useState(false);
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const loadMoreTargetRef = useRef<HTMLDivElement>(null);

  const sortedSuggestions = useMemo(() => {
    const query = keywordInput.trim().toLowerCase();
    const uniqueSuggestions = recipeSuggestions.filter(
      (recipe, index, suggestions) =>
        suggestions.findIndex((suggestion) => suggestion.title === recipe.title) === index
    );

    if (!query) {
      return uniqueSuggestions;
    }

    return [...uniqueSuggestions].sort((a, b) => {
      const aTitle = a.title.toLowerCase();
      const bTitle = b.title.toLowerCase();

      if (aTitle === query) return -1;
      if (bTitle === query) return 1;
      if (aTitle.startsWith(query) && !bTitle.startsWith(query)) return -1;
      if (!aTitle.startsWith(query) && bTitle.startsWith(query)) return 1;

      return a.title.localeCompare(b.title);
    });
  }, [keywordInput, recipeSuggestions]);

  const shouldShowSuggestions =
    showSuggestions &&
    keywordInput.trim().length > 0 &&
    (sortedSuggestions.length > 0 || isSuggestionsLoading);

  useEffect(() => {
    const target = loadMoreTargetRef.current;
    const root = scrollContainerRef.current;

    if (!target || !root || !hasNextRecipePage || isFetchingNextRecipePage) {
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          onLoadMoreRecipes();
        }
      },
      {
        root,
        rootMargin: "120px 0px",
        threshold: 0.1,
      }
    );

    observer.observe(target);

    return () => observer.disconnect();
  }, [hasNextRecipePage, isFetchingNextRecipePage, onLoadMoreRecipes]);

  const handleSearchSubmit = () => {
    setShowSuggestions(false);
    onSearchSubmit();
  };

  return (
    <div className="mx-auto flex h-[calc(100dvh-210px)] min-h-[500px] max-w-5xl flex-col md:h-[calc(100dvh-240px)] md:max-h-[760px]">
      <div className="shrink-0">
        <StepTitle
          stepLabel="1. 레시피 선택"
          description="만들고 싶은 술 이름을 검색하고 시뮬레이션에 사용할 레시피를 골라주세요."
        />

        <div className="mt-5 flex flex-col gap-3 rounded-2xl border border-[#dcc49e] bg-[#fffaf0]/30 p-3 shadow-[0_12px_28px_rgba(94,65,35,0.08)] sm:flex-row">
          <div className="relative flex-1">
            <div className="flex min-h-12 items-center gap-3 rounded-lg bg-white/70 px-4 shadow-[inset_0_1px_4px_rgba(0,0,0,0.08)]">
              <Search className="size-5 shrink-0 text-[#9a7a4a]" />
              <input
                type="text"
                value={keywordInput}
                onChange={(event) => {
                  onKeywordChange(event.target.value);
                  setShowSuggestions(true);
                }}
                onFocus={() => setShowSuggestions(true)}
                onBlur={() => window.setTimeout(() => setShowSuggestions(false), 150)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    handleSearchSubmit();
                  }
                }}
                placeholder="술 이름을 검색하거나 직접 입력해주세요"
                className="h-12 w-full rounded-lg bg-transparent text-sm font-semibold text-[#2f2418] outline-none placeholder:text-[#aa9270]"
              />
            </div>

            {shouldShowSuggestions ? (
              <div className="absolute left-0 right-0 top-[calc(100%+6px)] z-20 max-h-64 overflow-y-auto rounded-xl border border-[#f0dfc8] bg-white shadow-[0_12px_30px_rgba(100,60,10,0.16)]">
                {isSuggestionsLoading && sortedSuggestions.length === 0 ? (
                  <div className="flex items-center justify-center gap-2 px-4 py-3 text-xs font-semibold text-[#9a7a55]">
                    <Loader2 className="size-4 animate-spin" />
                    검색 중...
                  </div>
                ) : (
                  sortedSuggestions.map((recipe) => {
                    return (
                      <button
                        key={recipe.recipeId}
                        type="button"
                        onMouseDown={(event) => event.preventDefault()}
                        onClick={() => {
                          onSuggestionSelect(recipe);
                          setShowSuggestions(false);
                        }}
                        className="block w-full border-b border-[#faf0e8] bg-transparent px-4 py-3 text-left transition last:border-b-0 hover:bg-[#fdf5e8]"
                      >
                        <span className="flex items-start gap-2">
                          <span className="block ml-2 truncate text-sm font-bold text-[#3a2010]">
                            {recipe.title}
                          </span>
                        </span>
                      </button>
                    );
                  })
                )}
              </div>
            ) : null}
          </div>

          <button
            type="button"
            onClick={handleSearchSubmit}
            className={`${BROWN_CTA_CLASS} h-12 px-6`}
          >
            검색
          </button>
        </div>
      </div>

      <div
        ref={scrollContainerRef}
        className="simulation-recipe-results-scroll mt-4 min-h-0 flex-1 overflow-y-auto pr-1"
      >
        <div className="grid gap-2.5 md:grid-cols-2 xl:grid-cols-3">
          {isRecipesLoading ? <EmptyPanel text="레시피를 불러오는 중입니다." /> : null}
          {isRecipesError ? <EmptyPanel text="레시피 검색 중 문제가 발생했습니다." /> : null}
          {!isRecipesLoading && !isRecipesError && hasSearched && recipes.length === 0 ? (
            <EmptyPanel text="검색 결과가 없습니다." />
          ) : null}
          {!hasSearched ? (
            <EmptyPanel text="검색어를 입력하거나 추천 목록에서 술을 선택해주세요." />
          ) : null}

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
                  "relative min-h-38 overflow-hidden rounded-2xl border bg-[#fffaf0]/60 p-4 text-left transition",
                  isSelected
                    ? "border-[#d9a034] shadow-[0_12px_26px_rgba(191,133,32,0.18)]"
                    : "border-[#dcc49e] hover:border-[#c8932f]",
                ].join(" ")}
              >
                <div className="relative z-10">
                  <div className="flex items-start justify-between gap-3">
                    <p className="font-gowun text-xl font-bold leading-tight text-[#2f2418]">
                      {recipe.title}
                    </p>

                    {isSelected ? (
                      <CheckCircle2 className="size-5 shrink-0 text-[#c8932f]" />
                    ) : null}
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

        {hasSearched && recipes.length > 0 ? (
          <div ref={loadMoreTargetRef} className="py-5 text-center">
            {isFetchingNextRecipePage ? (
              <p className="flex items-center justify-center gap-2 text-xs font-semibold text-[#8b7355]">
                <Loader2 className="size-4 animate-spin" />더 불러오는 중...
              </p>
            ) : hasNextRecipePage ? (
              <p className="text-xs font-semibold text-[#c6aa82]">
                아래로 스크롤하면 더 불러옵니다.
              </p>
            ) : (
              <p className="text-xs font-semibold text-[#c6aa82]">모든 레시피를 불러왔습니다.</p>
            )}
          </div>
        ) : null}
      </div>

      <div className="mt-4 flex shrink-0 justify-center border-t border-[#dcc49e]/70 pt-4">
        <button
          type="button"
          disabled={!selectedRecipe}
          onClick={onNext}
          className="relative h-12 min-w-56 rounded-2xl bg-[#6b4320] px-7 text-sm font-bold text-white shadow-[0_10px_20px_rgba(94,65,35,0.2)] transition hover:bg-[#4f321a] disabled:cursor-not-allowed disabled:bg-[#b9a88c]"
        >
          <span className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 whitespace-nowrap">
            다음 단계로
          </span>
          <ChevronRight className="absolute right-7 top-1/2 size-4 -translate-y-1/2" />
        </button>
      </div>
    </div>
  );
};

export default StepOneRecipeSelect;

import { SlidersVertical } from "lucide-react";
import type { AdjustableIngredient, SimulationRecipeDetail } from "../types";
import SimulationIngredientAdjuster from "./SimulationIngredientAdjuster";

interface SimulationIngredientPanelProps {
  ingredients: AdjustableIngredient[];
  recipeDetail: SimulationRecipeDetail | null;
  isLoading: boolean;
  onAmountChange: (ingredientName: string, nextAmount: number) => void;
}

const SimulationIngredientPanel = ({
  ingredients,
  recipeDetail,
  isLoading,
  onAmountChange,
}: SimulationIngredientPanelProps) => {
  const literatureTitles = (recipeDetail?.literatureTitles ?? []).map(
    (literature) => literature.title
  );

  return (
    <section className="rounded-[28px] bg-white/85 p-4 shadow-[0_14px_40px_rgba(67,40,24,0.08)] backdrop-blur">
      <div className="mb-4 flex items-center gap-2 text-um-txtblack">
        <SlidersVertical className="size-5 text-um-lilacAsh" />
        <p className="text-xl font-gowun">재료 용량 조절</p>
      </div>

      {isLoading ? (
        <div className="rounded-2xl border border-dashed border-um-powderPetal px-4 py-10 text-center text-sm text-um-lilacAsh">
          재료 정보를 불러오는 중입니다...
        </div>
      ) : ingredients.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-um-powderPetal px-4 py-10 text-center text-sm text-um-lilacAsh">
          레시피를 선택하면 재료와 상세 정보가 표시됩니다.
        </div>
      ) : (
        <>
          {recipeDetail ? (
            <div className="mb-4 rounded-2xl border border-um-powderPetal bg-[#fffaf0] px-4 py-3 text-sm text-um-chocoBrown/80">
              <p className="text-base font-semibold text-um-txtblack">{recipeDetail.title}</p>
              {literatureTitles.length > 0 ? (
                <p className="truncate text-[10px] text-um-chocoBrown/70">
                  출처: {literatureTitles.join(", ")}
                </p>
              ) : null}
              <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1">
                <span className="text-xs">주종: {recipeDetail.categoryType || "-"}</span>
                <span className="text-xs">곡물: {recipeDetail.categoryGrain || "-"}</span>
                <span className="text-xs">속도: {recipeDetail.speed || "-"}</span>
              </div>
            </div>
          ) : null}
          <div className="max-h-50 space-y-3 overflow-y-auto pr-1">
            {ingredients.map((ingredient) => (
              <SimulationIngredientAdjuster
                key={ingredient.name}
                ingredient={ingredient}
                onAmountChange={onAmountChange}
              />
            ))}
          </div>
        </>
      )}
    </section>
  );
};

export default SimulationIngredientPanel;

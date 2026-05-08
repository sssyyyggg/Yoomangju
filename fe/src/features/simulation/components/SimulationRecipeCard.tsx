// import { FlaskConical } from "lucide-react";
import type { SimulationRecipeSummary } from "../types";

interface SimulationRecipeCardProps {
  recipe: SimulationRecipeSummary;
  isSelected: boolean;
  onSelect: (recipeId: number) => void;
}

const SimulationRecipeCard = ({ recipe, isSelected, onSelect }: SimulationRecipeCardProps) => {
  const literatureTitles = (recipe.literatureTitles ?? []).map((literature) => literature.title);

  return (
    <button
      type="button"
      onClick={() => onSelect(recipe.recipeId)}
      className={[
        "group relative w-full overflow-hidden rounded-2xl border px-4 py-3 text-left transition",
        "bg-linear-to-r from-[#fff7db] via-[#ffe8a6] to-[#ffd97e]",
        isSelected
          ? "border-um-camel shadow-[0_2px_2px_rgba(153,88,42,0.22)]"
          : "border-[#d8b36a]/70 shadow-[0_2px_2px_rgba(153,88,42,0.12)] hover:-translate-y-0.5 hover:shadow-[0_4px_4px_rgba(153,88,42,0.18)]",
      ].join(" ")}
    >
      {/* <div className="absolute inset-y-0 right-0 w-12 bg-[linear-gradient(135deg,transparent_0%,transparent_45%,rgba(153,88,42,0.28)_46%,rgba(153,88,42,0.28)_52%,transparent_53%)] opacity-80" /> */}
      <div className="flex items-start justify-between ">
        <div className="min-w-0">
          <div className="flex flex-row items-center gap-2">
            <p className="truncate text-md font-semibold text-um-txtblack">{recipe.title}</p>
            {literatureTitles.length > 0 ? (
              <p className="text-xs text-um-chocoBrown/80">{literatureTitles.join(", ")}</p>
            ) : null}
          </div>
          <p className="text-xs text-um-chocoBrown/80">{recipe.categoryType || "-"}</p>
        </div>
        {/* <FlaskConical className="mt-1 size-5 shrink-0 text-um-chocoBrown/65" /> */}
      </div>
      <div className="mt-2 flex flex-wrap gap-x-3 text-xs text-um-chocoBrown/80">
        <span>제조 방식: {recipe.categoryGrain || "-"}</span>
        <span>담금 방식: {recipe.categoryMash || "-"}</span>
        {/* <span>계절: {recipe.season || "-"}</span> */}
      </div>
      {/* {literatureTitles.length > 0 ? (
        <p className="mt-[2px] truncate text-[10px] text-um-chocoBrown/70">
          출처: {literatureTitles.join(", ")}
        </p>
      ) : null} */}
    </button>
  );
};

export default SimulationRecipeCard;

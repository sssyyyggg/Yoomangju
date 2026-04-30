import type { AdjustableIngredient } from "../types";

interface SimulationIngredientAdjusterProps {
  ingredient: AdjustableIngredient;
  onAmountChange: (ingredientName: string, nextAmount: number) => void;
}

const formatAmount = (amount: number) => {
  if (Number.isInteger(amount)) {
    return amount.toString();
  }

  return amount.toFixed(1);
};

const SimulationIngredientAdjuster = ({
  ingredient,
  onAmountChange,
}: SimulationIngredientAdjusterProps) => {
  return (
    <div className="rounded-2xl border border-[#d5b67f] bg-[#fffaf0] p-3 shadow-[0_6px_14px_rgba(153,88,42,0.08)]">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-md font-semibold text-um-txtblack">{ingredient.name}</p>
          <p className=" text-xs text-um-chocoBrown/75">
            기본량 : {formatAmount(ingredient.baseAmount)}
            {ingredient.unit}
          </p>
        </div>
        <p className="text-2xl leading-none text-um-txtblack">
          {formatAmount(ingredient.currentAmount)}
          <span className="ml-1 text-xl">{ingredient.unit}</span>
        </p>
      </div>

      <input
        type="range"
        min={ingredient.minAmount}
        max={ingredient.maxAmount}
        value={ingredient.currentAmount}
        onChange={(event) => onAmountChange(ingredient.name, Number(event.target.value))}
        className="mt-4 h-1 w-full cursor-pointer appearance-none rounded-full bg-um-powderPetal accent-um-chocoBrown"
      />

      <div className="flex justify-between text-xs text-um-chocoBrown/65">
        <span>
          {formatAmount(ingredient.minAmount)}
          {ingredient.unit}
        </span>
        <span>
          {formatAmount(ingredient.maxAmount)}
          {ingredient.unit}
        </span>
      </div>
    </div>
  );
};

export default SimulationIngredientAdjuster;

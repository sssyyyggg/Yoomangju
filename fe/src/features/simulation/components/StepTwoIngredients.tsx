import { useEffect, useRef } from "react";
import { Minus, Plus } from "lucide-react";
import {
  getIngredientImageSrc,
  getSimulationIngredientImageKey,
  type AdjustableIngredient,
  type SimulationRecipeSummary,
} from "@/features/simulation/types";
import { displayValue } from "@/features/simulation/hooks";
import EmptyPanel from "./EmptyPanel";
import StepActions from "./StepActions";
import StepTitle from "./StepTitle";

type StepTwoIngredientsProps = {
  selectedRecipe: SimulationRecipeSummary | null;
  recipeTitle?: string | null;
  ingredients: AdjustableIngredient[];
  isRecipeDetailLoading: boolean;
  canMoveToConditions: boolean;
  onAmountChange: (ingredientName: string, nextAmount: number) => void;
  onBack: () => void;
  onNext: () => void;
};

const StepTwoIngredients = ({
  selectedRecipe,
  recipeTitle,
  ingredients,
  isRecipeDetailLoading,
  canMoveToConditions,
  onAmountChange,
  onBack,
  onNext,
}: StepTwoIngredientsProps) => (
  <div className="mx-auto max-w-5xl">
    <div className="flex flex-col justify-between gap-3 md:flex-row md:items-end">
      <StepTitle stepLabel="2. 재료 및 용량 조절" description="재료의 양을 조절해보세요." />
      {selectedRecipe ? (
        <div className="rounded-full border border-[#dcc49e] bg-[#fffaf0] px-4 py-2 text-sm font-bold text-[#735431]">
          {displayValue(recipeTitle ?? selectedRecipe.title)}
        </div>
      ) : null}
    </div>

    <div className="mt-6 space-y-3">
      {isRecipeDetailLoading ? <EmptyPanel text="재료 정보를 불러오고 있어요." /> : null}
      {!isRecipeDetailLoading && ingredients.length === 0 ? (
        <EmptyPanel text="레시피를 선택하면 재료가 표시됩니다." />
      ) : null}

      {ingredients.map((ingredient) => (
        <IngredientRow
          key={ingredient.name}
          ingredient={ingredient}
          onAmountChange={onAmountChange}
        />
      ))}
    </div>

    <StepActions onBack={onBack} onNext={onNext} nextDisabled={!canMoveToConditions} />
  </div>
);

type IngredientRowProps = {
  ingredient: AdjustableIngredient;
  onAmountChange: (ingredientName: string, nextAmount: number) => void;
};

const IngredientRow = ({ ingredient, onAmountChange }: IngredientRowProps) => {
  const imageKey = getSimulationIngredientImageKey(ingredient.name);
  const imageSrc = getIngredientImageSrc(imageKey);
  const unit = ingredient.unit || "g";
  const amountRef = useRef(ingredient.currentAmount);
  const intervalRef = useRef<number | null>(null);

  const stopPressing = () => {
    if (intervalRef.current === null) {
      return;
    }

    window.clearInterval(intervalRef.current);
    intervalRef.current = null;
  };

  useEffect(() => {
    amountRef.current = ingredient.currentAmount;
  }, [ingredient.currentAmount]);

  useEffect(() => {
    return () => stopPressing();
  }, []);

  const clampAmount = (value: number) =>
    Math.min(ingredient.maxAmount, Math.max(ingredient.minAmount, value));

  const changeAmount = (delta: number) => {
    const nextAmount = clampAmount(amountRef.current + delta);
    amountRef.current = nextAmount;
    onAmountChange(ingredient.name, nextAmount);
  };

  const startPressing = (delta: number) => {
    stopPressing();
    changeAmount(delta);
    intervalRef.current = window.setInterval(() => changeAmount(delta), 120);
  };

  const handleRangeChange = (nextAmount: number) => {
    amountRef.current = nextAmount;
    onAmountChange(ingredient.name, nextAmount);
  };

  return (
    <div className="flex flex-col gap-4 rounded-[22px] border border-[#dcc49e] bg-[#fffaf0]/80 p-4 shadow-[0_8px_20px_rgba(94,65,35,0.06)] max-[484px]:gap-3 max-[484px]:p-3 md:flex-row md:items-center">
      <div className="flex shrink-0 items-center justify-start gap-4 max-[484px]:gap-3 md:w-67.5">
        <div className="flex size-16 shrink-0 items-center justify-center rounded-2xl border border-[#e0c9a4] bg-[#f4e4c6] max-[484px]:size-13">
          <img src={imageSrc} alt="" className="size-11 object-contain max-[484px]:size-9" />
        </div>

        <div className="min-w-0 text-left">
          <p className="truncate font-gowun text-xl text-[#2f2418] max-[484px]:text-lg">
            {ingredient.name}
          </p>
          <p className="mt-1 text-xs font-semibold text-[#9c7b4e]">
            레시피 기준 {formatAmountForDisplay(ingredient.baseAmount, unit)}
          </p>
        </div>
      </div>

      <div className="min-w-0 flex-1 rounded-2xl border border-[#ead8bb] bg-white/55 px-3 py-3 md:ml-auto">
        <div className="grid grid-cols-[32px_minmax(0,1fr)_32px_96px] items-center gap-3 max-[484px]:grid-cols-[28px_minmax(0,1fr)_28px] max-[484px]:gap-x-2 max-[484px]:gap-y-2">
          <AmountStepButton
            direction="decrease"
            disabled={ingredient.currentAmount <= ingredient.minAmount}
            label={`${ingredient.name} 용량 10${unit} 줄이기`}
            onPressStart={() => startPressing(-10)}
            onPressEnd={stopPressing}
          />
          <input
            type="range"
            min={ingredient.minAmount}
            max={ingredient.maxAmount}
            step={10}
            value={ingredient.currentAmount}
            onChange={(event) => handleRangeChange(Number(event.target.value))}
            className="h-1.5 w-full cursor-pointer appearance-none rounded-full bg-[#dfc8a3] accent-[#c8932f]"
          />
          <AmountStepButton
            direction="increase"
            disabled={ingredient.currentAmount >= ingredient.maxAmount}
            label={`${ingredient.name} 용량 10${unit} 늘리기`}
            onPressStart={() => startPressing(10)}
            onPressEnd={stopPressing}
          />
          <IngredientAmount
            amount={ingredient.currentAmount}
            unit={unit}
            className="max-[484px]:hidden"
          />
        </div>
        <div className="mt-1 grid grid-cols-[32px_minmax(0,1fr)_32px_96px] gap-3 text-[13px] font-semibold text-[#9c7b4e] max-[484px]:grid-cols-[28px_minmax(0,1fr)_28px] max-[484px]:gap-x-2">
          <span />
          <div>
            <div className="flex justify-between">
              <span>{formatAmountForDisplay(ingredient.minAmount, unit)}</span>
              <span>{formatAmountForDisplay(ingredient.maxAmount, unit)}</span>
            </div>
          </div>
          <span />
          <span />
        </div>
        <IngredientAmount
          amount={ingredient.currentAmount}
          unit={unit}
          className="mt-2 hidden w-auto text-right max-[484px]:block"
        />
      </div>
    </div>
  );
};

type AmountStepButtonProps = {
  direction: "decrease" | "increase";
  disabled: boolean;
  label: string;
  onPressStart: () => void;
  onPressEnd: () => void;
};

const AmountStepButton = ({
  direction,
  disabled,
  label,
  onPressStart,
  onPressEnd,
}: AmountStepButtonProps) => (
  <button
    type="button"
    disabled={disabled}
    onPointerDown={(event) => {
      event.currentTarget.setPointerCapture(event.pointerId);
      onPressStart();
    }}
    onPointerUp={onPressEnd}
    onPointerCancel={onPressEnd}
    onPointerLeave={onPressEnd}
    className="flex size-6 shrink-0 touch-none items-center justify-center rounded-full border border-[#d6bc91] bg-[#fffaf0] text-[#9c7b4e] transition hover:border-[#c8932f] hover:text-[#6b4320] disabled:cursor-not-allowed disabled:opacity-45 max-[484px]:size-7"
    aria-label={label}
  >
    {direction === "decrease" ? <Minus className="size-5" /> : <Plus className="size-5" />}
  </button>
);

type IngredientAmountProps = {
  amount: number;
  unit: string;
  className?: string;
};

const IngredientAmount = ({ amount, unit, className = "" }: IngredientAmountProps) => (
  <div className={["w-24 shrink-0 text-right text-[#5d3e1d]", className].join(" ")}>
    <p className="text-xl font-bold leading-none max-[484px]:text-lg md:text-2xl">
      {formatAmountForDisplay(amount, unit)}
    </p>
    {shouldShowRawAmount(amount, unit) ? (
      <p className="mt-1 text-[11px] font-semibold leading-none text-[#9c7b4e]">
        ({formatRawAmount(amount, unit)})
      </p>
    ) : null}
  </div>
);

const formatAmountForDisplay = (amount: number, unit: string) => {
  if (unit === "g" && amount >= 1000) {
    return `${formatConvertedAmount(amount / 1000)}kg`;
  }

  if (unit === "ml" && amount >= 1000) {
    return `${formatConvertedAmount(amount / 1000)}L`;
  }

  return `${amount}${unit}`;
};

const shouldShowRawAmount = (amount: number, unit: string) =>
  (unit === "g" || unit === "ml") && amount >= 1000;

const formatRawAmount = (amount: number, unit: string) => `${amount.toLocaleString()}${unit}`;

const formatConvertedAmount = (value: number) =>
  Number.isInteger(value) ? String(value) : value.toFixed(1).replace(/\.0$/, "");

export default StepTwoIngredients;

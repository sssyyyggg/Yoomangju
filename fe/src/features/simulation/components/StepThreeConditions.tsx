import type { ReactNode } from "react";
import { CalendarDays, Thermometer } from "lucide-react";
import StepActions from "./StepActions";
import StepTitle from "./StepTitle";

type StepThreeConditionsProps = {
  temperature: number;
  fermentationDays: number;
  canMoveToConditions: boolean;
  onTemperatureChange: (value: number) => void;
  onFermentationDaysChange: (value: number) => void;
  onBack: () => void;
  onNext: () => void;
};

const StepThreeConditions = ({
  temperature,
  fermentationDays,
  canMoveToConditions,
  onTemperatureChange,
  onFermentationDaysChange,
  onBack,
  onNext,
}: StepThreeConditionsProps) => (
  <div className="mx-auto max-w-5xl">
    <StepTitle stepLabel="3. 온도와 날짜 설정" description="발효 환경을 설정해주세요." />

    <div className="mt-4 grid gap-5 lg:grid-cols-2">
      <ConditionCard
        icon={<Thermometer className="size-6 text-[#4c7a58]" />}
        label="발효 온도"
        value={`${temperature}°C`}
        minLabel="5°C"
        maxLabel="35°C"
        min={5}
        max={35}
        valueNumber={temperature}
        onChange={onTemperatureChange}
      />
      <ConditionCard
        icon={<CalendarDays className="size-6 text-[#4c7a58]" />}
        label="발효 기간"
        value={`${fermentationDays}일`}
        minLabel="1일"
        maxLabel="60일"
        min={1}
        max={60}
        valueNumber={fermentationDays}
        onChange={onFermentationDaysChange}
      />
    </div>

    <div className="mt-5 rounded-2xl border border-[#dcc49e] bg-[#fffdf5] p-5 text-sm leading-6 text-[#735431]">
      <p className="font-bold text-[#2f2418]">TIP</p>
      <p className="mt-1">
        온도와 기간은 발효 균형을 크게 바꾸는 조건입니다. 가볍게 조절한 뒤 결과를 비교해보세요.
      </p>
    </div>

    <StepActions onBack={onBack} onNext={onNext} nextDisabled={!canMoveToConditions} />
  </div>
);

type ConditionCardProps = {
  icon: ReactNode;
  label: string;
  value: string;
  minLabel: string;
  maxLabel: string;
  min: number;
  max: number;
  valueNumber: number;
  onChange: (value: number) => void;
};

const ConditionCard = ({
  icon,
  label,
  value,
  minLabel,
  maxLabel,
  min,
  max,
  valueNumber,
  onChange,
}: ConditionCardProps) => {
  const unit = value.replace(String(valueNumber), "");

  const commitInputValue = (inputValue: string) => {
    const normalizedValue = inputValue.trim().replace(",", ".");
    const numericValue = Number(normalizedValue);

    if (!Number.isFinite(numericValue)) {
      return;
    }

    const nextValue = Math.min(max, Math.max(min, Math.round(numericValue)));
    onChange(nextValue);
  };

  return (
    <div className="rounded-2xl border border-[#dcc49e] bg-[#fffaf0] p-4 shadow-[0_12px_28px_rgba(94,65,35,0.08)]">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="flex size-11 items-center justify-center rounded-xl bg-[#e7ead4]">
            {icon}
          </span>
          <p className="font-bold text-[#2f2418]">{label}</p>
        </div>
        <div className="flex shrink-0 items-center justify-end gap-1 text-[#5d3e1d]">
          <input
            key={valueNumber}
            type="text"
            inputMode="numeric"
            defaultValue={String(valueNumber)}
            onBlur={(event) => commitInputValue(event.currentTarget.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.currentTarget.blur();
              }
            }}
            aria-label={`${label} input`}
            className="w-20 rounded-xl border border-[#ead8bb] bg-white/75 px-2 py-1 text-right text-3xl font-bold leading-none text-[#5d3e1d] outline-none transition focus:border-[#7b5630] max-[484px]:w-16 max-[484px]:text-2xl"
          />
          <span className="text-2xl font-bold leading-none max-[484px]:text-xl">{unit}</span>
        </div>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        value={valueNumber}
        onChange={(event) => onChange(Number(event.target.value))}
        className="mt-6 h-1.5 w-full cursor-pointer appearance-none rounded-full bg-[#dfc8a3] accent-[#7b5630]"
      />
      <div className="mt-2 flex justify-between text-md font-semibold text-[#8b6a3d]">
        <span>{minLabel}</span>
        <span>{maxLabel}</span>
      </div>
    </div>
  );
};

export default StepThreeConditions;

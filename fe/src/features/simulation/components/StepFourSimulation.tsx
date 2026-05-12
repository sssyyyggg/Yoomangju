import { motion } from "framer-motion";
import { Sparkles } from "lucide-react";
import { BROWN_CTA_CLASS, FERMENTATION_PHASES } from "@/features/simulation/constants";
import { displayValue, getFeedbackPreview } from "@/features/simulation/hooks";
import {
  getSimulationStatusLabel,
  type SimulationRecipeSummary,
} from "@/features/simulation/types";
import FermentationMotion from "./FermentationMotion";
import ResultCard from "./ResultCard";
import StepTitle from "./StepTitle";

type StepFourSimulationProps = {
  selectedRecipe: SimulationRecipeSummary | null;
  ingredientCount: number;
  motionIngredients: Array<{
    name: string;
    imageSrc: string;
  }>;
  temperature: number;
  fermentationDays: number;
  progress: number;
  phase: string;
  isFermenting: boolean;
  isSimulationPending: boolean;
  canRunSimulation: boolean;
  isResultRevealed: boolean;
  resultImageSrc: string | null;
  title?: string | null;
  status?: string | null;
  estimatedAbv?: string | null;
  sweetness?: string | null;
  acidity?: string | null;
  expertFeedback?: string | null;
  onBack: () => void;
  onRunSimulation: () => void;
  onReset: () => void;
};

const StepFourSimulation = ({
  selectedRecipe,
  ingredientCount,
  motionIngredients,
  temperature,
  fermentationDays,
  progress,
  phase,
  isFermenting,
  isSimulationPending,
  canRunSimulation,
  isResultRevealed,
  resultImageSrc,
  title,
  status,
  estimatedAbv,
  sweetness,
  acidity,
  expertFeedback,
  onBack,
  onRunSimulation,
  onReset,
}: StepFourSimulationProps) => (
  <div className="mx-auto max-w-5xl">
    <StepTitle
      stepLabel="4. 시뮬레이션 진행"
      // description="발효 과정을 시뮬레이션하고 있어요."
      description=""
    />

    {!isResultRevealed ? (
      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_320px]">
        <div className="rounded-[30px] border border-[#dcc49e] bg-[#fffaf0] p-6 shadow-[0_16px_36px_rgba(94,65,35,0.1)]">
          <FermentationMotion
            isActive={isFermenting || isSimulationPending}
            ingredients={motionIngredients}
          />

          <div className="mt-6">
            <div className="mb-2 flex items-center justify-between text-sm font-bold text-[#735431]">
              <span>{phase}</span>
              <span>{progress}%</span>
            </div>
            <div className="h-3 overflow-hidden rounded-full bg-[#dfc8a3]">
              <motion.div
                className="h-full rounded-full bg-[linear-gradient(90deg,#8c5d2d,#d9a034,#f3d478)]"
                animate={{ width: `${progress}%` }}
                transition={{ duration: 0.25 }}
              />
            </div>
            <div className="mt-4 grid grid-cols-5 gap-2">
              {FERMENTATION_PHASES.map((item) => {
                const isCurrent = item === phase;
                return (
                  <div
                    key={item}
                    className={[
                      "rounded-xl px-2 py-2 text-center text-[11px] font-bold",
                      isCurrent ? "bg-[#d9a034] text-white" : "bg-white/70 text-[#8b6a3d]",
                    ].join(" ")}
                  >
                    {item}
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        <div className="rounded-[26px] border border-[#dcc49e] bg-[#fffdf5] p-5 shadow-[0_12px_28px_rgba(94,65,35,0.08)]">
          <p className="font-gowun text-2xl text-[#2f2418]">
            {displayValue(selectedRecipe?.title, "선택된 레시피")}
          </p>
          <div className="mt-5 space-y-3 text-sm font-semibold text-[#735431]">
            <InfoLine label="재료" value={`${ingredientCount}개`} />
            <InfoLine label="온도" value={`${temperature}°C`} />
            <InfoLine label="기간" value={`${fermentationDays}일`} />
          </div>
          <button
            type="button"
            disabled={!canRunSimulation}
            onClick={onRunSimulation}
            className={`${BROWN_CTA_CLASS} mt-6 h-13 w-full disabled:cursor-not-allowed disabled:bg-[#b9a88c]`}
          >
            {isFermenting || isSimulationPending ? "시뮬레이션 중" : "시뮬레이션 시작"}
            <Sparkles className="size-4" />
          </button>
          <button
            type="button"
            onClick={onBack}
            className="mt-3 h-11 w-full rounded-2xl border border-[#dcc49e] bg-white/70 text-sm font-bold text-[#735431] transition hover:border-[#c8932f]"
          >
            이전 단계로
          </button>
        </div>
      </div>
    ) : (
      <div className="mt-6 space-y-5">
        <div className="grid gap-5 lg:grid-cols-[minmax(0,1.05fr)_minmax(280px,0.95fr)] lg:items-stretch">
          <div className="rounded-[28px] border border-[#dcc49e] bg-[#fffaf0] p-4 shadow-[0_14px_30px_rgba(94,65,35,0.1)]">
            {resultImageSrc ? (
              <img
                src={resultImageSrc}
                alt={displayValue(status, "시뮬레이션 결과")}
                className="h-80 w-full rounded-[22px] object-contain md:h-96 lg:h-full"
              />
            ) : (
              <div className="flex h-80 items-center justify-center rounded-[22px] bg-white/75 text-center font-bold text-[#8b6a3d] md:h-96 lg:h-full">
                결과 카드
              </div>
            )}
          </div>

          <div className="flex flex-col gap-3">
            {/* <div className="rounded-3xl border border-[#dcc49e] bg-[#fffdf5] p-5">
              <p className="text-sm font-bold text-[#8b6a3d]">시뮬레이션 결과</p>
              <p className="mt-1 font-gowun text-2xl text-[#2f2418]">
                {getSimulationStatusLabel(status, "결과 대기")}
              </p>
            </div> */}

            <ResultCard label="원본 레시피" value={displayValue(title)} />
            <ResultCard
              label="시뮬레이션 결과"
              value={getSimulationStatusLabel(status, "결과 대기")}
            />
            <ResultCard label="예상 도수" value={displayValue(estimatedAbv)} />
            <ResultCard label="단맛" value={displayValue(sweetness)} />
            <ResultCard label="산미" value={displayValue(acidity)} />
          </div>
        </div>

        <div className="space-y-4">
          <div className="rounded-3xl border border-[#dcc49e] bg-[#fffaf0] p-5">
            <p className="text-sm font-bold text-[#8b6a3d]">AI 한 줄 평</p>
            <p className="mt-2 text-lg font-bold text-[#2f2418]">
              {getFeedbackPreview(expertFeedback)}
            </p>
          </div>

          <div className="rounded-3xl border border-[#dcc49e] bg-white/80 p-5">
            <p className="text-sm font-bold text-[#8b6a3d]">상세 결과</p>
            <p className="mt-2 whitespace-pre-line leading-7 text-[#4d3925]">
              {displayValue(expertFeedback, "시뮬레이션 응답이 도착하면 상세 분석이 표시됩니다.")}
            </p>
          </div>

          <button type="button" onClick={onReset} className={`${BROWN_CTA_CLASS} h-12 min-w-44`}>
            다시 설정하기
          </button>
        </div>
      </div>
    )}
  </div>
);

type InfoLineProps = {
  label: string;
  value: string;
};

const InfoLine = ({ label, value }: InfoLineProps) => (
  <div className="flex items-center justify-between rounded-2xl bg-[#fff4dc] px-4 py-3">
    <span>{label}</span>
    <span className="text-[#2f2418]">{value}</span>
  </div>
);

export default StepFourSimulation;

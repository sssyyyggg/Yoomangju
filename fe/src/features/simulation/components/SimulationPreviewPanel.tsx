import { Beaker, FlaskConical, Loader2, Sparkles } from "lucide-react";
import type { SimulationResult } from "../types";

interface SimulationPreviewPanelProps {
  temperature: number;
  fermentationDays: number;
  result: SimulationResult | null;
  isReady: boolean;
  isPending: boolean;
  isError: boolean;
  onTemperatureChange: (value: number) => void;
  onFermentationDaysChange: (value: number) => void;
  onRunSimulation: () => void;
}

const SimulationPreviewPanel = ({
  temperature,
  fermentationDays,
  result,
  isReady,
  isPending,
  isError,
  onTemperatureChange,
  onFermentationDaysChange,
  onRunSimulation,
}: SimulationPreviewPanelProps) => {
  const canRun = isReady && !isPending;

  return (
    <section className="relative min-h-135 rounded-4xl bg-white/88 p-5 shadow-[0_18px_48px_rgba(67,40,24,0.08)]">
      <div className="grid gap-5 lg:grid-cols-[minmax(0,360px)_minmax(0,1fr)]">
        <div className="space-y-4">
          <div>
            <p className="font-gowun text-2xl text-um-txtblack">발효 조건</p>
            <p className="mt-1 text-sm text-um-chocoBrown/70">
              선택한 레시피의 재료 배합과 발효 환경을 바탕으로 결과를 예측합니다.
            </p>
          </div>

          <label className="block rounded-2xl border border-um-powderPetal bg-[#fffaf0] p-4">
            <div className="flex items-center justify-between gap-3 text-sm font-semibold text-um-txtblack">
              <span>발효 온도</span>
              <span>{temperature}°C</span>
            </div>
            <input
              type="range"
              min={5}
              max={35}
              value={temperature}
              onChange={(event) => onTemperatureChange(Number(event.target.value))}
              className="mt-4 h-1 w-full cursor-pointer appearance-none rounded-full bg-um-powderPetal accent-um-chocoBrown"
            />
            <div className="mt-2 flex justify-between text-xs text-um-chocoBrown/65">
              <span>5°C</span>
              <span>35°C</span>
            </div>
          </label>

          <label className="block rounded-2xl border border-um-powderPetal bg-[#fffaf0] p-4">
            <div className="flex items-center justify-between gap-3 text-sm font-semibold text-um-txtblack">
              <span>발효 기간</span>
              <span>{fermentationDays}일</span>
            </div>
            <input
              type="range"
              min={1}
              max={60}
              value={fermentationDays}
              onChange={(event) => onFermentationDaysChange(Number(event.target.value))}
              className="mt-4 h-1 w-full cursor-pointer appearance-none rounded-full bg-um-powderPetal accent-um-chocoBrown"
            />
            <div className="mt-2 flex justify-between text-xs text-um-chocoBrown/65">
              <span>1일</span>
              <span>60일</span>
            </div>
          </label>

          <button
            type="button"
            disabled={!canRun}
            onClick={onRunSimulation}
            className="flex h-12 w-full items-center justify-center gap-2 rounded-2xl bg-um-chocoBrown px-4 text-sm font-semibold text-white transition hover:bg-um-txtblack disabled:cursor-not-allowed disabled:bg-um-lilacAsh/45"
          >
            {isPending ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <Sparkles className="size-4" />
            )}
            시뮬레이션 실행
          </button>
        </div>

        <div className="min-h-127 rounded-[28px] border-[3px] border-dashed border-um-lavender/70 bg-[radial-gradient(circle_at_top,_rgba(255,247,219,0.65),_rgba(255,255,255,0.98)_52%)] p-5">
          {result ? (
            <div className="space-y-4">
              <div className="flex items-center gap-2 text-um-txtblack">
                <FlaskConical className="size-5 text-um-lilacAsh" />
                <p className="font-gowun text-2xl">예측 결과</p>
              </div>

              <div className="grid gap-3 md:grid-cols-3">
                <div className="rounded-2xl bg-white/90 p-4 shadow-[0_8px_20px_rgba(67,40,24,0.06)]">
                  <p className="text-xs text-um-chocoBrown/65">상태</p>
                  <p className="mt-1 text-lg font-semibold text-um-txtblack">
                    {result.simulationStatus}
                  </p>
                </div>
                <div className="rounded-2xl bg-white/90 p-4 shadow-[0_8px_20px_rgba(67,40,24,0.06)]">
                  <p className="text-xs text-um-chocoBrown/65">예상 도수</p>
                  <p className="mt-1 text-lg font-semibold text-um-txtblack">
                    {result.estimatedAbv}
                  </p>
                </div>
                <div className="rounded-2xl bg-white/90 p-4 shadow-[0_8px_20px_rgba(67,40,24,0.06)]">
                  <p className="text-xs text-um-chocoBrown/65">맛 예측</p>
                  <p className="mt-1 text-sm font-semibold text-um-txtblack">
                    단맛 {result.tastePrediction.sweetness}
                  </p>
                  <p className="text-sm font-semibold text-um-txtblack">
                    산미 {result.tastePrediction.acidity}
                  </p>
                </div>
              </div>

              <div className="rounded-2xl bg-white/90 p-5 text-sm leading-6 text-um-chocoBrown shadow-[0_8px_20px_rgba(67,40,24,0.06)]">
                <p className="mb-2 font-semibold text-um-txtblack">AI 전문가 피드백</p>
                <p>{result.expertFeedback}</p>
              </div>
            </div>
          ) : (
            <div className="flex h-full min-h-115 flex-col items-center justify-center px-6 text-center">
              <Beaker className="mb-4 size-12 text-um-lilacAsh" strokeWidth={1.6} />
              <p className="font-gowun text-2xl text-um-txtblack">시뮬레이션 대기 중</p>
              <p className="mt-2 max-w-100 text-sm leading-6 text-um-chocoBrown/70">
                레시피를 선택하고 재료 배합을 조절한 뒤 발효 조건을 입력해 주세요.
              </p>
              {isError ? (
                <p className="mt-4 rounded-xl bg-red-50 px-4 py-2 text-sm text-red-700">
                  시뮬레이션 요청에 실패했습니다. 조건을 확인한 뒤 다시 시도해 주세요.
                </p>
              ) : null}
            </div>
          )}
        </div>
      </div>
    </section>
  );
};

export default SimulationPreviewPanel;

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { motion } from "framer-motion";
import {
  CheckCircle2,
  FlaskConical,
  Pause,
  Play,
  Sparkles,
  Sprout,
  Timer,
  Volume2,
  Waves,
} from "lucide-react";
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
  ttsAudioBase64?: string | null;
  onBack: () => void;
  onRunSimulation: () => void;
  onReset: () => void;
};

const AUDIO_CHUNK_SIZE = 8192;
const FERMENTATION_PHASE_ICONS = [Sprout, Waves, FlaskConical, Timer, CheckCircle2] as const;

const inferAudioMimeType = (base64: string) => {
  if (base64.startsWith("UklGR")) {
    return "audio/wav";
  }

  if (base64.startsWith("T2dn")) {
    return "audio/ogg";
  }

  return "audio/mpeg";
};

const createAudioBlobFromBase64 = (base64Audio: string) => {
  const trimmedAudio = base64Audio.trim();
  const dataUrlMatch = trimmedAudio.match(/^data:(audio\/[\w.+-]+);base64,(.+)$/i);
  const mimeType = dataUrlMatch?.[1] ?? inferAudioMimeType(trimmedAudio);
  const base64 = (dataUrlMatch?.[2] ?? trimmedAudio)
    .replace(/\s/g, "")
    .replace(/-/g, "+")
    .replace(/_/g, "/");
  const binary = window.atob(base64);
  const byteArrays: ArrayBuffer[] = [];

  for (let offset = 0; offset < binary.length; offset += AUDIO_CHUNK_SIZE) {
    const slice = binary.slice(offset, offset + AUDIO_CHUNK_SIZE);
    const buffer = new ArrayBuffer(slice.length);
    const bytes = new Uint8Array(buffer);

    for (let index = 0; index < slice.length; index += 1) {
      bytes[index] = slice.charCodeAt(index);
    }

    byteArrays.push(buffer);
  }

  return new Blob(byteArrays, { type: mimeType });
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
  ttsAudioBase64,
  onBack,
  onRunSimulation,
  onReset,
}: StepFourSimulationProps) => {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [isTtsPlaying, setIsTtsPlaying] = useState(false);
  const [hasTtsAutoplayFailed, setHasTtsAutoplayFailed] = useState(false);
  const ttsButtonLabel = isTtsPlaying ? "일시정지" : "음성 듣기";
  const ttsAudioUrl = useMemo(() => {
    if (!ttsAudioBase64) {
      return null;
    }

    try {
      return URL.createObjectURL(createAudioBlobFromBase64(ttsAudioBase64));
    } catch {
      return null;
    }
  }, [ttsAudioBase64]);

  useEffect(() => {
    return () => {
      if (ttsAudioUrl) {
        URL.revokeObjectURL(ttsAudioUrl);
      }
    };
  }, [ttsAudioUrl]);

  const playTtsAudio = useCallback(async () => {
    const audioElement = audioRef.current;

    if (!audioElement) {
      return;
    }

    try {
      setHasTtsAutoplayFailed(false);
      await audioElement.play();
      setIsTtsPlaying(true);
    } catch {
      setIsTtsPlaying(false);
      setHasTtsAutoplayFailed(true);
    }
  }, []);

  useEffect(() => {
    if (!isResultRevealed || !ttsAudioUrl) {
      return;
    }

    const timerId = window.setTimeout(() => {
      void playTtsAudio();
    }, 250);

    return () => window.clearTimeout(timerId);
  }, [isResultRevealed, playTtsAudio, ttsAudioUrl]);

  useEffect(() => {
    if (isResultRevealed) {
      return;
    }

    audioRef.current?.pause();
  }, [isResultRevealed]);

  const handleTtsButtonClick = () => {
    const audioElement = audioRef.current;

    if (!audioElement) {
      return;
    }

    if (audioElement.paused || audioElement.ended) {
      if (audioElement.ended) {
        audioElement.currentTime = 0;
      }

      void playTtsAudio();
      return;
    }

    audioElement.pause();
  };

  return (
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
              <div className="mt-4 grid grid-cols-5 gap-2 max-[484px]:gap-1.5">
                {FERMENTATION_PHASES.map((item) => {
                  const isCurrent = item === phase;
                  const PhaseIcon =
                    FERMENTATION_PHASE_ICONS[FERMENTATION_PHASES.indexOf(item)] ?? Sparkles;
                  return (
                    <div
                      key={item}
                      className={[
                        "flex min-h-9 items-center justify-center rounded-xl px-2 py-2 text-center text-[11px] font-bold max-[484px]:min-h-8 max-[484px]:px-1",
                        isCurrent ? "bg-[#d9a034] text-white" : "bg-white/70 text-[#8b6a3d]",
                      ].join(" ")}
                      title={item}
                    >
                      <span className="max-[484px]:sr-only">{item}</span>
                      <PhaseIcon className="hidden size-4 max-[484px]:block" aria-hidden="true" />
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

            <div className="flex h-full flex-col justify-between gap-3">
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
              {ttsAudioUrl ? (
                <button
                  type="button"
                  onClick={handleTtsButtonClick}
                  className="mt-3 inline-flex h-10 items-center gap-2 rounded-2xl border border-[#dcc49e] bg-white/80 px-4 text-sm font-bold text-[#735431] transition hover:border-[#c8932f] hover:bg-[#fff4dc]"
                >
                  {isTtsPlaying ? <Pause className="size-4" /> : <Play className="size-4" />}
                  {ttsButtonLabel}
                  <Volume2 className="size-4" />
                </button>
              ) : null}
              {hasTtsAutoplayFailed ? (
                <p className="mt-2 text-xs font-semibold text-[#8b6a3d]">
                  브라우저 정책으로 자동 재생이 막혔어요. TTS 듣기 버튼을 눌러 재생해주세요.
                </p>
              ) : null}
              {ttsAudioUrl ? (
                <audio
                  ref={audioRef}
                  src={ttsAudioUrl}
                  preload="auto"
                  onPlay={() => setIsTtsPlaying(true)}
                  onPause={() => setIsTtsPlaying(false)}
                  onEnded={() => setIsTtsPlaying(false)}
                />
              ) : null}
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
};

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

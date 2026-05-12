import { FERMENTATION_PHASES } from "@/features/simulation/constants";
import type { SimulationRecipeSummary } from "@/features/simulation/types";

export const roundToTen = (value: number) => Math.max(0, Math.round(value / 10) * 10);

export const ceilToTen = (value: number) => Math.max(10, Math.ceil(value / 10) * 10);

export const displayValue = (value?: string | number | null, fallback = "-") => {
  if (value === null || value === undefined || value === "") {
    return fallback;
  }

  return String(value);
};

export const isMeaningfulText = (value?: string | number | null) => {
  if (value === null || value === undefined) {
    return false;
  }

  const normalizedValue = String(value).trim();
  return normalizedValue !== "" && normalizedValue !== "string" && normalizedValue !== "None";
};

export const getLiteratureTitleText = (
  literatures?: SimulationRecipeSummary["literatureTitles"],
) => {
  const titles =
    literatures
      ?.map((literature) => {
        if (typeof literature === "string") {
          return literature;
        }

        return literature?.title;
      })
      .filter(isMeaningfulText) ?? [];

  return titles.length > 0 ? titles.join(", ") : "문헌 정보 없음";
};

export const getFeedbackPreview = (feedback?: string | null) => {
  const normalizedFeedback = displayValue(
    feedback,
    "발효 조건을 기준으로 한 결과를 확인해 보세요.",
  );
  return normalizedFeedback.split(/[.!?。]\s*/)[0] || normalizedFeedback;
};

export const getProgressPhase = (progress: number) => {
  const index = Math.min(
    FERMENTATION_PHASES.length - 1,
    Math.floor(progress / (100 / FERMENTATION_PHASES.length)),
  );
  return FERMENTATION_PHASES[index];
};

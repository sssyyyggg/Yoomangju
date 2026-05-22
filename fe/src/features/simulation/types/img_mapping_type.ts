import defaultNurukExcess from "@/assets/images/simulation/default_nuruk_excess.webp";
import defaultNurukShortage from "@/assets/images/simulation/default_nuruk_shortage.webp";
import defaultOverFermented from "@/assets/images/simulation/default_over_fermented.webp";
import defaultUnderFermented from "@/assets/images/simulation/default_under_fermented.webp";
import defaultWaterExcess from "@/assets/images/simulation/default_water_excess.webp";
import defaultWaterShortage from "@/assets/images/simulation/default_water_shortage.webp";
import defaultGrainShortage from "@/assets/images/simulation/default_GRAIN_SHORTAGE.webp";
import defaultPerfectBalance from "@/assets/images/simulation/default_perfect_balance.webp";
import jungtangjuNurukExcess from "@/assets/images/simulation/jungtangju_nuruk_excess.webp";
import jungtangjuNurukShortage from "@/assets/images/simulation/jungtangju_nuruk_shortage.webp";
import jungtangjuOverFermented from "@/assets/images/simulation/jungtangju_over_fermented.webp";
import jungtangjuUnderFermented from "@/assets/images/simulation/jungtangju_under_fermented.webp";
import jungtangjuWaterExcess from "@/assets/images/simulation/jungtangju_water_excess.webp";
import jungtangjuWaterShortage from "@/assets/images/simulation/jungtangju_water_shortage.webp";
import jungtangjuGrainShortage from "@/assets/images/simulation/jungtangju_GRAIN_SHORTAGE.webp";
import jungtangjuPerfectBalance from "@/assets/images/simulation/jungtangju_perfect_balance.webp";
import pureGrainWineNurukExcess from "@/assets/images/simulation/pureGrainWine_nuruk_excess.webp";
import pureGrainWineNurukShortage from "@/assets/images/simulation/pureGrainWine_nuruk_shortage.webp";
import pureGrainWineOverFermented from "@/assets/images/simulation/pureGrainWine_over_fermented.webp";
import pureGrainWineUnderFermented from "@/assets/images/simulation/pureGrainWine_under_fermented.webp";
import pureGrainWineWaterExcess from "@/assets/images/simulation/pureGrainWine_water_excess.webp";
import pureGrainWineWaterShortage from "@/assets/images/simulation/pureGrainWine_water_shortage.webp";
import pureGrainWineGrainShortage from "@/assets/images/simulation/pureGrainWine_GRAIN_SHORTAGE.webp";
import pureGrainWinePerfectBalance from "@/assets/images/simulation/pureGrainWine_perfect_balance.webp";
import yakjuNurukExcess from "@/assets/images/simulation/yakju_nuruk_excess.webp";
import yakjuNurukShortage from "@/assets/images/simulation/yakju_nuruk_shortage.webp";
import yakjuOverFermented from "@/assets/images/simulation/yakju_over_fermented.webp";
import yakjuUnderFermented from "@/assets/images/simulation/yakju_under_fermented.webp";
import yakjuWaterExcess from "@/assets/images/simulation/yakju_water_excess.webp";
import yakjuWaterShortage from "@/assets/images/simulation/yakju_water_shortage.webp";
import yakjuGrainShortage from "@/assets/images/simulation/yakju_GRAIN_SHORTAGE.webp";
import yakjuPerfectBalance from "@/assets/images/simulation/yakju_perfect_balance.webp";
import environmentError from "@/assets/images/simulation/environment_error.webp";

export const SIMULATION_CATEGORY_GRAIN_KEYS = [
  "순곡주",
  "None",
  "일반주",
  "약용주",
  "중탕주",
] as const;

export type SimulationCategoryGrain = (typeof SIMULATION_CATEGORY_GRAIN_KEYS)[number];

export const SIMULATION_CATEGORY_GRAIN_IMAGE_PREFIX_MAP = {
  순곡주: "pureGrainWine",
  None: "default",
  일반주: "default",
  약용주: "yakju",
  중탕주: "jungtangju",
} as const satisfies Record<SimulationCategoryGrain, SimulationResultImagePrefix>;

export const SIMULATION_RESULT_STATUSES = [
  "WATER_EXCESS",
  "WATER_SHORTAGE",
  "NURUK_EXCESS",
  "NURUK_SHORTAGE",
  "OVER_FERMENTED",
  "UNDER_FERMENTED",
  "GRAIN_SHORTAGE",
  "ENVIRONMENT_ERROR",
  "PERFECT_BALANCE",
] as const;

export type SimulationResultStatus = (typeof SIMULATION_RESULT_STATUSES)[number];

export type SimulationStatus = SimulationResultStatus;

export const SIMULATION_RESULT_STATUS_LABEL_MAP = {
  WATER_EXCESS: "수분 과다",
  WATER_SHORTAGE: "수분 부족",
  NURUK_EXCESS: "누룩 과다",
  NURUK_SHORTAGE: "누룩 부족",
  OVER_FERMENTED: "과발효",
  UNDER_FERMENTED: "미발효",
  GRAIN_SHORTAGE: "곡물 부족",
  ENVIRONMENT_ERROR: "온도 이상",
  PERFECT_BALANCE: "황금 비율",
} as const satisfies Record<SimulationResultStatus, string>;

export const isSimulationResultStatus = (
  status?: string | null
): status is SimulationResultStatus => {
  if (!status) {
    return false;
  }

  return SIMULATION_RESULT_STATUSES.includes(status as SimulationResultStatus);
};

export const getSimulationStatusLabel = (
  status?: SimulationResultStatus | string | null,
  fallback = "알 수 없음"
) => {
  if (!status) {
    return fallback;
  }

  if (isSimulationResultStatus(status)) {
    return SIMULATION_RESULT_STATUS_LABEL_MAP[status];
  }

  return status;
};

export const SIMULATION_RESULT_IMAGE_STATUS_MAP = {
  WATER_EXCESS: "water_excess",
  WATER_SHORTAGE: "water_shortage",
  NURUK_EXCESS: "nuruk_excess",
  NURUK_SHORTAGE: "nuruk_shortage",
  OVER_FERMENTED: "over_fermented",
  UNDER_FERMENTED: "under_fermented",
  GRAIN_SHORTAGE: "GRAIN_SHORTAGE",
  PERFECT_BALANCE: "perfect_balance",
} as const satisfies Partial<Record<SimulationResultStatus, SimulationResultImageStatusSuffix>>;

export type SimulationResultImagePrefix = "pureGrainWine" | "default" | "yakju" | "jungtangju";

export type SimulationResultImageStatusSuffix =
  | "water_excess"
  | "water_shortage"
  | "nuruk_excess"
  | "nuruk_shortage"
  | "over_fermented"
  | "under_fermented"
  | "GRAIN_SHORTAGE"
  | "perfect_balance";

export type SimulationResultImageFilename =
  `${SimulationResultImagePrefix}_${SimulationResultImageStatusSuffix}.webp`;

export type SimulationResultImageKey =
  `${SimulationResultImagePrefix}_${SimulationResultImageStatusSuffix}`;

export const SIMULATION_RESULT_IMAGE_SOURCE_MAP = {
  pureGrainWine_water_excess: pureGrainWineWaterExcess,
  pureGrainWine_water_shortage: pureGrainWineWaterShortage,
  pureGrainWine_nuruk_excess: pureGrainWineNurukExcess,
  pureGrainWine_nuruk_shortage: pureGrainWineNurukShortage,
  pureGrainWine_over_fermented: pureGrainWineOverFermented,
  pureGrainWine_under_fermented: pureGrainWineUnderFermented,
  pureGrainWine_GRAIN_SHORTAGE: pureGrainWineGrainShortage,
  pureGrainWine_perfect_balance: pureGrainWinePerfectBalance,
  default_water_excess: defaultWaterExcess,
  default_water_shortage: defaultWaterShortage,
  default_nuruk_excess: defaultNurukExcess,
  default_nuruk_shortage: defaultNurukShortage,
  default_over_fermented: defaultOverFermented,
  default_under_fermented: defaultUnderFermented,
  default_GRAIN_SHORTAGE: defaultGrainShortage,
  default_perfect_balance: defaultPerfectBalance,
  yakju_water_excess: yakjuWaterExcess,
  yakju_water_shortage: yakjuWaterShortage,
  yakju_nuruk_excess: yakjuNurukExcess,
  yakju_nuruk_shortage: yakjuNurukShortage,
  yakju_over_fermented: yakjuOverFermented,
  yakju_under_fermented: yakjuUnderFermented,
  yakju_GRAIN_SHORTAGE: yakjuGrainShortage,
  yakju_perfect_balance: yakjuPerfectBalance,
  jungtangju_water_excess: jungtangjuWaterExcess,
  jungtangju_water_shortage: jungtangjuWaterShortage,
  jungtangju_nuruk_excess: jungtangjuNurukExcess,
  jungtangju_nuruk_shortage: jungtangjuNurukShortage,
  jungtangju_over_fermented: jungtangjuOverFermented,
  jungtangju_under_fermented: jungtangjuUnderFermented,
  jungtangju_GRAIN_SHORTAGE: jungtangjuGrainShortage,
  jungtangju_perfect_balance: jungtangjuPerfectBalance,
} as const satisfies Partial<Record<SimulationResultImageKey, string>>;

type SimulationResultImageParams = {
  categoryGrain?: string | null;
  category_grain?: string | null;
  simulationStatus?: string | null;
};

export const getSimulationResultImageFilename = ({
  categoryGrain,
  category_grain,
  simulationStatus,
}: SimulationResultImageParams): SimulationResultImageFilename | null => {
  if (!isSimulationResultStatus(simulationStatus) || simulationStatus === "ENVIRONMENT_ERROR") {
    return null;
  }

  const normalizedCategoryGrain = categoryGrain ?? category_grain ?? "None";
  const prefix =
    SIMULATION_CATEGORY_GRAIN_IMAGE_PREFIX_MAP[normalizedCategoryGrain as SimulationCategoryGrain];
  const suffix = SIMULATION_RESULT_IMAGE_STATUS_MAP[simulationStatus];

  if (!prefix || !suffix) {
    return null;
  }

  return `${prefix}_${suffix}.webp`;
};

export const getSimulationResultImageSrc = (result: SimulationResultImageParams): string | null => {
  if (result.simulationStatus === "ENVIRONMENT_ERROR") {
    return environmentError;
  }

  const filename = getSimulationResultImageFilename(result);

  if (!filename) {
    return null;
  }

  const imageKey = filename.replace(".webp", "") as keyof typeof SIMULATION_RESULT_IMAGE_SOURCE_MAP;
  return SIMULATION_RESULT_IMAGE_SOURCE_MAP[imageKey] ?? null;
};

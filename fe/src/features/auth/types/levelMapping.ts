import nurukBabyImg from "@/assets/images/level/nuruk_baby.webp";
import nurukExpertImg from "@/assets/images/level/nuruk_expert.webp";
import nurukJuniorImg from "@/assets/images/level/nuruk_junior.webp";
import nurukMasterImg from "@/assets/images/level/nuruk_master.webp";

export const USER_LEVELS = [
  {
    levelName: "초보 양조자",
    requiredExp: 0,
    image: nurukBabyImg,
  },
  {
    levelName: "견습 양조자",
    requiredExp: 100,
    image: nurukJuniorImg,
  },
  {
    levelName: "숙련 양조자",
    requiredExp: 300,
    image: nurukExpertImg,
  },
  {
    levelName: "장인 양조자",
    requiredExp: 700,
    image: nurukMasterImg,
  },
] as const;

export type UserLevelName = (typeof USER_LEVELS)[number]["levelName"];

export const MAX_LEVEL_EXP = USER_LEVELS[USER_LEVELS.length - 1].requiredExp;

export function getUserLevelMeta(levelName: string) {
  return USER_LEVELS.find((level) => level.levelName === levelName) ?? USER_LEVELS[0];
}

export function getNextUserLevelMeta(levelName: string) {
  const currentLevelIndex = USER_LEVELS.findIndex((level) => level.levelName === levelName);

  if (currentLevelIndex < 0 || currentLevelIndex >= USER_LEVELS.length - 1) {
    return null;
  }

  return USER_LEVELS[currentLevelIndex + 1];
}

export function getLevelProgressPercent(levelName: string, currentExp: number): number {
  const currentLevel = getUserLevelMeta(levelName);
  const nextLevel = getNextUserLevelMeta(levelName);

  if (!nextLevel) {
    return 100;
  }

  const currentLevelExp = currentLevel.requiredExp;
  const nextLevelExp = nextLevel.requiredExp;
  const levelRange = nextLevelExp - currentLevelExp;

  if (levelRange <= 0) {
    return 0;
  }

  return Math.min(100, Math.max(0, ((currentExp - currentLevelExp) / levelRange) * 100));
}

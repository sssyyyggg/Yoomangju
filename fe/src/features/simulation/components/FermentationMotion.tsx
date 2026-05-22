import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import ddugImage from "@/assets/images/simulation/ddug.webp";
import oougiFrontImage from "@/assets/images/simulation/oougi_f.webp";
import oougiImage from "@/assets/images/simulation/oougi.webp";

type MotionIngredient = {
  name: string;
  imageSrc: string;
};

type FermentationMotionProps = {
  isActive: boolean;
  ingredients: MotionIngredient[];
};

const MAX_VISIBLE_INGREDIENTS = 6;
const INGREDIENT_DROP_DELAY = 0.55;
const INGREDIENT_DROP_DURATION = 1.55;
const INGREDIENT_DROP_STAGGER = 0.42;
const INGREDIENT_DROP_Y = 120;
const INGREDIENT_SETTLE_Y = 172;
const LID_DROP_DURATION = 1.05;
const MOTION_LOOP_DURATION = 1.8;
const INGREDIENT_LANDING_SPACING = 50;
const COMPACT_INGREDIENT_LANDING_SPACING = 22;
const NARROW_INGREDIENT_LANDING_SPACING = 12;
const COMPACT_VIEWPORT_QUERY = "(max-width: 484px)";
const NARROW_VIEWPORT_QUERY = "(max-width: 432px)";
const NURUK_FRAME_INTERVAL_MS = 1000;
const NURUK_STAGE_FRAME_COUNT = 10;
const NURUK_STAGE_ORDER = ["nuruk_baby", "nuruk_junior", "nuruk_expert", "nuruk_master"] as const;

const nurukFrameModules = import.meta.glob<string>("@/assets/images/simulation/ani_source/*.webp", {
  eager: true,
  import: "default",
});

const nurukFrames = NURUK_STAGE_ORDER.flatMap((stage) =>
  Array.from({ length: NURUK_STAGE_FRAME_COUNT }, (_, index) => {
    const frameNumber = index + 1;
    const frameEntry = Object.entries(nurukFrameModules).find(([path]) =>
      path.endsWith(`${stage}_${frameNumber}.webp`)
    );

    return frameEntry
      ? {
          stage,
          src: frameEntry[1],
        }
      : null;
  }).filter((frame): frame is { stage: (typeof NURUK_STAGE_ORDER)[number]; src: string } =>
    Boolean(frame)
  )
);

const FermentationMotion = ({ isActive, ingredients }: FermentationMotionProps) => {
  const isCompactViewport = useCompactViewport();
  const isNarrowViewport = useNarrowViewport();
  const visibleIngredients = ingredients.slice(0, MAX_VISIBLE_INGREDIENTS);
  const motionIngredients =
    visibleIngredients.length > 0
      ? visibleIngredients
      : [{ name: "재료", imageSrc: oougiFrontImage }];
  const lastDropDelay =
    INGREDIENT_DROP_DELAY + (motionIngredients.length - 1) * INGREDIENT_DROP_STAGGER;
  const lidDropDelay = isActive ? lastDropDelay + INGREDIENT_DROP_DURATION + 0.25 : 0;
  const motionLoopDelay = isActive ? lidDropDelay + LID_DROP_DURATION : 0;
  const ingredientLandingSpacing = isNarrowViewport
    ? NARROW_INGREDIENT_LANDING_SPACING
    : isCompactViewport
      ? COMPACT_INGREDIENT_LANDING_SPACING
      : INGREDIENT_LANDING_SPACING;

  return (
    <div className="relative mx-auto h-86 max-w-xl overflow-hidden rounded-[28px] border border-[#e0c9a4] bg-[radial-gradient(circle_at_center,#fff8df_0%,#f1dfbd_58%,#e2cba7_100%)]">
      <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(180deg,rgba(255,255,255,0.28),rgba(255,255,255,0)_42%)]" />

      <NurukFrameAnimation key={isActive ? "active" : "idle"} isActive={isActive} />

      <motion.div
        className="absolute left-1/2 top-29.5 z-10 h-48 w-72 -translate-x-1/2 max-[432px]:w-64"
        animate={
          isActive
            ? {
                x: [0, -6, 6, -4, 4, 0],
                rotate: [0, -1.8, 1.8, -1.1, 1.1, 0],
              }
            : { x: 0, rotate: 0 }
        }
        transition={
          isActive
            ? {
                duration: MOTION_LOOP_DURATION,
                delay: motionLoopDelay,
                repeat: Infinity,
                repeatDelay: 0.2,
                ease: "easeInOut",
              }
            : { duration: 0.2 }
        }
      >
        <img
          src={oougiImage}
          alt=""
          className="absolute inset-0 z-0 h-full w-full object-contain"
        />

        <div className="absolute left-1/2 -top-26 z-10 flex w-[88%] -translate-x-1/2 items-center justify-center gap-3 max-[432px]:gap-1.5">
          {motionIngredients.map((ingredient, index) => (
            <motion.div
              key={`${ingredient.name}-${index}`}
              className="flex size-12 items-center justify-center rounded-2xl border border-[#dcc49e] bg-[#fffaf0]/90 shadow-[0_8px_18px_rgba(94,65,35,0.1)] max-[432px]:size-10"
              initial={false}
              animate={
                isActive
                  ? {
                      x: [
                        0,
                        getIngredientLandingX(
                          index,
                          motionIngredients.length,
                          ingredientLandingSpacing
                        ),
                        getIngredientLandingX(
                          index,
                          motionIngredients.length,
                          ingredientLandingSpacing
                        ),
                      ],
                      y: [0, INGREDIENT_DROP_Y, INGREDIENT_SETTLE_Y],
                      scale: [1, 0.9, 0.68],
                      rotate: [0, index % 2 === 0 ? -12 : 12, 0],
                      opacity: [1, 1, 0],
                    }
                  : { x: 0, y: 0, scale: 1, rotate: 0, opacity: 1 }
              }
              transition={
                isActive
                  ? {
                      duration: INGREDIENT_DROP_DURATION,
                      delay: INGREDIENT_DROP_DELAY + index * INGREDIENT_DROP_STAGGER,
                      ease: "easeInOut",
                      times: [0, 0.7, 1],
                    }
                  : { duration: 0.25 }
              }
            >
              <img
                src={ingredient.imageSrc}
                alt={ingredient.name}
                className="size-8 object-contain max-[432px]:size-7"
              />
            </motion.div>
          ))}
        </div>

        <div className="absolute left-1/2 top-18 z-10 flex w-36 -translate-x-1/2 flex-wrap items-center justify-center gap-1 max-[432px]:w-30">
          {motionIngredients.map((ingredient, index) => (
            <motion.img
              key={`inside-${ingredient.name}-${index}`}
              src={ingredient.imageSrc}
              alt=""
              className="size-8 object-contain max-[432px]:size-7"
              initial={false}
              animate={
                isActive
                  ? {
                      opacity: [0, 0, 1],
                      scale: [0.4, 0.4, 0.82],
                      y: [10, 10, 0],
                    }
                  : { opacity: 0, scale: 0.4, y: -12 }
              }
              transition={
                isActive
                  ? {
                      duration: 0.25,
                      delay:
                        INGREDIENT_DROP_DELAY +
                        index * INGREDIENT_DROP_STAGGER +
                        INGREDIENT_DROP_DURATION * 0.75,
                      ease: "easeOut",
                    }
                  : { duration: 0.2 }
              }
            />
          ))}
        </div>

        <img
          src={oougiFrontImage}
          alt=""
          className="absolute inset-0 z-20 h-full w-full object-contain"
        />
      </motion.div>

      <motion.div
        className="absolute left-1/2 z-40 h-38 w-auto -translate-x-1/2 max-[432px]:h-36"
        initial={false}
        animate={
          isActive
            ? {
                x: 3,
                y: [-90, 56, 48],
                rotate: [0, -5, 0],
                opacity: [0, 1, 1],
              }
            : { x: 3, y: -90, rotate: 0, opacity: 0 }
        }
        transition={
          isActive
            ? {
                duration: LID_DROP_DURATION,
                delay: lidDropDelay,
                ease: "easeInOut",
                times: [0, 0.82, 1],
              }
            : { duration: 0.25 }
        }
      >
        <motion.img
          src={ddugImage}
          alt=""
          className="h-full w-auto object-contain drop-shadow-[0_12px_16px_rgba(76,49,22,0.22)]"
          animate={
            isActive
              ? {
                  x: [0, -6, 6, -4, 4, 0],
                  rotate: [0, 2.2, -2.2, 1.4, -1.4, 0],
                }
              : { x: 0, rotate: 0 }
          }
          transition={
            isActive
              ? {
                  duration: MOTION_LOOP_DURATION,
                  delay: motionLoopDelay,
                  repeat: Infinity,
                  repeatDelay: 0.2,
                  ease: "easeInOut",
                }
              : { duration: 0.2 }
          }
        />
      </motion.div>

      <motion.div
        className="absolute bottom-9 left-1/2 h-6 w-64 -translate-x-1/2 rounded-full bg-[#5d3e1d]/20 blur-md"
        animate={isActive ? { scaleX: [1, 1.08, 1], opacity: [0.28, 0.42, 0.28] } : {}}
        transition={{ duration: MOTION_LOOP_DURATION, delay: motionLoopDelay, repeat: Infinity }}
      />
    </div>
  );
};

const useCompactViewport = () => {
  const [isCompactViewport, setIsCompactViewport] = useState(() =>
    typeof window === "undefined" ? false : window.matchMedia(COMPACT_VIEWPORT_QUERY).matches
  );

  useEffect(() => {
    const mediaQuery = window.matchMedia(COMPACT_VIEWPORT_QUERY);
    const handleChange = (event: MediaQueryListEvent) => setIsCompactViewport(event.matches);

    mediaQuery.addEventListener("change", handleChange);
    return () => mediaQuery.removeEventListener("change", handleChange);
  }, []);

  return isCompactViewport;
};

const useNarrowViewport = () => {
  const [isNarrowViewport, setIsNarrowViewport] = useState(() =>
    typeof window === "undefined" ? false : window.matchMedia(NARROW_VIEWPORT_QUERY).matches
  );

  useEffect(() => {
    const mediaQuery = window.matchMedia(NARROW_VIEWPORT_QUERY);
    const handleChange = (event: MediaQueryListEvent) => setIsNarrowViewport(event.matches);

    mediaQuery.addEventListener("change", handleChange);
    return () => mediaQuery.removeEventListener("change", handleChange);
  }, []);

  return isNarrowViewport;
};

const getIngredientLandingX = (index: number, total: number, spacing: number) => {
  const centerOffset = (total - 1) / 2;
  return (centerOffset - index) * spacing;
};

const NurukFrameAnimation = ({ isActive }: { isActive: boolean }) => {
  const [frameIndex, setFrameIndex] = useState(0);
  const currentFrame = nurukFrames[frameIndex] ?? nurukFrames[0];
  const isOnLeft = currentFrame?.stage === "nuruk_baby" || currentFrame?.stage === "nuruk_junior";

  useEffect(() => {
    if (!isActive || nurukFrames.length === 0) {
      return;
    }

    const timerId = window.setInterval(() => {
      setFrameIndex((currentIndex) =>
        currentIndex >= nurukFrames.length - 1 ? currentIndex : currentIndex + 1
      );
    }, NURUK_FRAME_INTERVAL_MS);

    return () => window.clearInterval(timerId);
  }, [isActive]);

  if (!isActive || !currentFrame) {
    return null;
  }

  return (
    <div
      className={[
        "pointer-events-none absolute top-34 z-30 h-46 w-46 drop-shadow-[0_12px_16px_rgba(76,49,22,0.18)] max-[484px]:top-30 max-[484px]:h-31 max-[484px]:w-31",
        isOnLeft ? "left-19 max-[484px]:left-10" : "right-19 max-[484px]:right-10",
      ].join(" ")}
    >
      {nurukFrames.map((frame, index) => (
        <img
          key={`${frame.stage}-${index}`}
          src={frame.src}
          alt=""
          className={[
            "absolute inset-0 h-full w-full object-contain",
            index === frameIndex ? "visible opacity-100" : "invisible opacity-0",
          ].join(" ")}
        />
      ))}
    </div>
  );
};

export default FermentationMotion;

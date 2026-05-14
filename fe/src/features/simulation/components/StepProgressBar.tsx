import { BookOpen, FlaskConical, SlidersHorizontal, Thermometer } from "lucide-react";
import { SIMULATION_STEPS } from "@/features/simulation/constants";
import type { SimulationStep } from "@/features/simulation/types";

type StepProgressBarProps = {
  currentStep: SimulationStep;
  onStepChange: (step: SimulationStep) => void;
};

const StepProgressBar = ({ currentStep, onStepChange }: StepProgressBarProps) => (
  // <div className="sticky top-0 z-20 rounded-[8px] border border-[#d8bf97] bg-[#fff8e9]/92 px-3 py-4 shadow-[0_8px_28px_rgba(97,69,35,0.08)] backdrop-blur md:px-8">
  <div className="grid grid-cols-4 items-start gap-1 md:gap-3">
    {SIMULATION_STEPS.map((step, index) => {
      const isActive = currentStep === step.id;
      const isPassed = currentStep > step.id;

      return (
        <button
          key={step.id}
          type="button"
          disabled={step.id > currentStep}
          onClick={() => {
            if (step.id <= currentStep) {
              onStepChange(step.id);
            }
          }}
          className="group relative flex min-w-0 flex-col items-center gap-2 disabled:cursor-not-allowed"
        >
          {index > 0 ? (
            <span
              className={[
                "absolute right-1/2 top-5 h-px w-full -translate-x-5",
                isPassed || isActive ? "bg-[#d3a23a]" : "bg-[#d9c2a0]",
              ].join(" ")}
            />
          ) : null}
          <span
            className={[
              "relative z-10 flex size-10 items-center justify-center rounded-full border text-sm transition md:size-11",
              isActive
                ? "border-[#b57a18] bg-[#d9a034] text-white shadow-[0_6px_14px_rgba(191,133,32,0.28)]"
                : isPassed
                  ? "border-[#c8983d] bg-[#f5ddb0] text-[#7b5630]"
                  : "border-[#d7bf99] bg-[#fbf0dc] text-[#8b6a3d]",
            ].join(" ")}
          >
            {getStepIcon(step.id)}
          </span>
          <span
            className={[
              "truncate text-[11px] font-bold md:text-xs",
              isActive ? "text-[#5d3e1d]" : "text-[#8b6a3d]",
            ].join(" ")}
          >
            <span className="hidden md:inline">{step.title}</span>
            <span className="md:hidden">{step.compactTitle}</span>
          </span>
        </button>
      );
    })}
  </div>
  // </div>
);

const getStepIcon = (step: SimulationStep) => {
  switch (step) {
    case 1:
      return <BookOpen className="size-5" />;
    case 2:
      return <SlidersHorizontal className="size-5" />;
    case 3:
      return <Thermometer className="size-5" />;
    case 4:
      return <FlaskConical className="size-5" />;
    default:
      return null;
  }
};

export default StepProgressBar;

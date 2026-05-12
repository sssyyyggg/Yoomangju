import { ChevronLeft, ChevronRight } from "lucide-react";
import { BROWN_CTA_CLASS } from "@/features/simulation/constants";

type StepActionsProps = {
  onBack: () => void;
  onNext: () => void;
  nextDisabled?: boolean;
};

const StepActions = ({ onBack, onNext, nextDisabled = false }: StepActionsProps) => (
  <div className="mt-7 flex flex-col-reverse gap-3 sm:flex-row sm:justify-center">
    <button
      type="button"
      onClick={onBack}
      className="inline-flex h-12 items-center justify-center gap-2 rounded-2xl border border-[#dcc49e] bg-white/70 px-6 text-sm font-bold text-[#735431] transition hover:border-[#c8932f]"
    >
      <ChevronLeft className="size-4" />
      이전 단계로
    </button>
    <button
      type="button"
      disabled={nextDisabled}
      onClick={onNext}
      className={`${BROWN_CTA_CLASS} h-12 px-7 disabled:cursor-not-allowed disabled:bg-[#b9a88c]`}
    >
      다음 단계로
      <ChevronRight className="size-4" />
    </button>
  </div>
);

export default StepActions;

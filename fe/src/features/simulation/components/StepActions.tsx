import { ChevronLeft, ChevronRight } from "lucide-react";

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
      className="relative h-12 w-full rounded-2xl border border-[#dcc49e] bg-white/70 px-6 text-sm font-bold text-[#735431] transition hover:border-[#c8932f] sm:w-44"
    >
      <ChevronLeft className="absolute left-6 top-1/2 size-4 -translate-y-1/2" />
      <span className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 whitespace-nowrap">
        이전 단계로
      </span>
    </button>
    <button
      type="button"
      disabled={nextDisabled}
      onClick={onNext}
      className="relative h-12 w-full rounded-2xl bg-[#6b4320] px-7 text-sm font-bold text-white shadow-[0_10px_20px_rgba(94,65,35,0.2)] transition hover:bg-[#4f321a] disabled:cursor-not-allowed disabled:bg-[#b9a88c] sm:w-44"
    >
      <span className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 whitespace-nowrap">
        다음 단계로
      </span>
      <ChevronRight className="absolute right-7 top-1/2 size-4 -translate-y-1/2" />
    </button>
  </div>
);

export default StepActions;

import { motion } from "framer-motion";
import { BROWN_CTA_CLASS } from "@/features/simulation/constants";
import { getSimulationStatusLabel, type SimulationResult } from "@/features/simulation/types";

type ResultRevealModalProps = {
  resultImageSrc: string | null;
  result?: SimulationResult;
  onClose: () => void;
  onConfirm: () => void;
};

const ResultRevealModal = ({ resultImageSrc, result, onConfirm }: ResultRevealModalProps) => (
  <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#2a1b0d]/45 px-5 backdrop-blur-sm">
    <motion.div
      initial={{ rotateY: 90, scale: 0.86, opacity: 0 }}
      animate={{ rotateY: 0, scale: 1, opacity: 1 }}
      transition={{ duration: 0.55, ease: "easeOut" }}
      className="relative w-full max-w-sm rounded-[30px] border border-[#d9a034] bg-[#fff8e9] p-5 shadow-[0_28px_80px_rgba(47,36,24,0.28)]"
    >
      {/* <button
        type="button"
        onClick={onClose}
        className="absolute right-4 top-4 flex size-9 items-center justify-center rounded-full bg-[#f1dfbd] text-[#735431]"
        aria-label="닫기"
      >
        <X className="size-4" />
      </button> */}

      <div className="rounded-3xl border border-[#dcc49e] bg-[#fffaf0] p-4">
        {/* <div className="mb-3 flex items-center justify-between">
          <span className="rounded-full bg-[#7b5630] px-3 py-1 text-xs font-bold text-white">
            RESULT CARD
          </span>
          <Sparkles className="size-5 animate-pulse text-[#d9a034]" />
        </div> */}
        {resultImageSrc ? (
          <img
            src={resultImageSrc}
            alt={getSimulationStatusLabel(result?.simulationStatus, "시뮬레이션 결과")}
            className="h-full w-full rounded-2xl object-contain"
          />
        ) : (
          <div className="flex h-80 items-center justify-center rounded-2xl bg-white/80 text-center text-xl font-bold text-[#735431]">
            {getSimulationStatusLabel(result?.simulationStatus, "결과 카드")}
          </div>
        )}
        <p className="mt-4 text-center font-gowun text-2xl leading-normal text-[#2f2418]">
          <span className="text-[#8b5e34]">{result?.source}</span> 속 <br />
          비법으로 빚어진
          <br />
          <span className="text-3xl font-bold text-[#5d3e1d]">{result?.title}</span>
          (이)가
          <br />
          {getSimulationStatusLabel(result?.simulationStatus)} (으)로 <br />
          제조 되었습니다.
        </p>
      </div>

      <button type="button" onClick={onConfirm} className={`${BROWN_CTA_CLASS} mt-4 h-12 w-full`}>
        확인
      </button>
    </motion.div>
  </div>
);

export default ResultRevealModal;

import { Search } from "lucide-react";
import Input from "@/shared/components/common/Input";

interface SimulationSearchInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
}

const SimulationSearchInput = ({
  value,
  onChange,
  onSubmit,
}: SimulationSearchInputProps) => {
  return (
    <div className="flex items-center gap-2">
      <div className="min-w-0 flex-1">
        <Input
          value={value}
          onChange={onChange}
          onEnter={onSubmit}
          placeholder="발효할 레시피를 조회하세요..."
          icon={<Search className="size-4 text-um-lilacAsh" strokeWidth={2.2} />}
        />
      </div>
      <button
        type="button"
        onClick={onSubmit}
        aria-label="레시피 검색"
        className="flex h-[41px] w-[41px] shrink-0 items-center justify-center rounded-xl border border-um-powderPetal bg-white text-um-lilacAsh transition hover:border-um-camel hover:text-um-chocoBrown"
      >
        <Search className="size-4" strokeWidth={2.2} />
      </button>
    </div>
  );
};

export default SimulationSearchInput;

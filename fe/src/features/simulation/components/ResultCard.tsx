type ResultCardProps = {
  label: string;
  value: string;
};

const ResultCard = ({ label, value }: ResultCardProps) => (
  <div className="rounded-[22px] border border-[#dcc49e] bg-[#fffaf0] p-5 shadow-[0_8px_18px_rgba(94,65,35,0.07)]">
    <p className="text-sm font-bold text-[#8b6a3d]">{label}</p>
    <p className="mt-2 font-gowun text-2xl font-bold text-[#2f2418]">{value}</p>
  </div>
);

export default ResultCard;

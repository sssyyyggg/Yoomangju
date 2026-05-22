type EmptyPanelProps = {
  text: string;
};

const EmptyPanel = ({ text }: EmptyPanelProps) => (
  <div className="rounded-2xl border border-dashed border-[#d6bc91] bg-[#fffdf5]/30 p-10 text-center text-sm font-semibold text-[#8b6a3d] md:col-span-2 xl:col-span-3">
    {text}
  </div>
);

export default EmptyPanel;

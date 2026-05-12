type StepTitleProps = {
  stepLabel: string;
  description: string;
};

const StepTitle = ({ stepLabel, description }: StepTitleProps) => (
  <div>
    <p className="font-gowun text-2xl font-bold text-[#2f2418] md:text-2xl">{stepLabel}</p>
    <p className="mt-2 text-sm font-semibold text-[#8b6a3d]">{description}</p>
  </div>
);

export default StepTitle;

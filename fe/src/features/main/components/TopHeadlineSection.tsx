import React from 'react';
import backgroundTop from '@/assets/images/homeImage/backgroundTop.webp';

const TopHeadlineSection: React.FC = () => {
  return (
    <section
      className="relative w-full flex flex-col items-center justify-center py-[120px] px-6"
      style={{
        backgroundImage: `linear-gradient(to bottom, rgba(255, 255, 255, 0) 0%, rgba(255, 255, 255, 1) 100%), url(${backgroundTop})`,
        backgroundSize: 'cover',
        backgroundPosition: 'center',
        backgroundRepeat: 'no-repeat',
      }}
    >
      <div className="max-w-[900px] w-full text-center flex flex-col items-center gap-5">
        {/* 장식 라인 */}
        <div className="w-12 h-1 bg-[#C4956A] rounded-full opacity-65 mb-3" />

        <h1
          className="font-[900] text-[#3a2010] leading-[1.3] tracking-[-0.03em] break-keep m-0"
          style={{ fontSize: 'clamp(2rem, 5vw, 3.5rem)' }}
        >
          우리나라 방방곡곡,<br /> 숨겨진 명주를 찾아서
        </h1>

        <p
          className="text-[1.125rem] font-medium text-[#8b7355] opacity-85 tracking-[0.04em] mt-2"
        >
          대한민국 전통주의 모든 것, 유망주
        </p>
      </div>
    </section>
  );
};

export default TopHeadlineSection;

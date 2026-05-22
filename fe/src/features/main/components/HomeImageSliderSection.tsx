import React from 'react';

// 배경 이미지는 public 폴더에 복사하거나 import 사용
// 현재 구조에 맞게 직접 import
import backgroundImg from '@/assets/images/homeImage/background.webp';
import headlinerImg from '@/assets/images/homeImage/headliner.webp';
import sul1 from '@/assets/images/homeImage/sul1.webp';
import sul2 from '@/assets/images/homeImage/sul2.webp';
import sul3 from '@/assets/images/homeImage/sul3.webp';
import sul4 from '@/assets/images/homeImage/sul4.webp';
import sul5 from '@/assets/images/homeImage/sul5.webp';
import sul6 from '@/assets/images/homeImage/sul6.webp';
import sul7 from '@/assets/images/homeImage/sul7.webp';
import sul8 from '@/assets/images/homeImage/sul8.webp';

// 백엔드 연동 시 이 배열을 API 응답으로 교체하면 됩니다.
const SLIDER_IMAGES: { src: string; alt: string }[] = [
  { src: sul1, alt: '전통주 이미지 1' },
  { src: sul2, alt: '전통주 이미지 2' },
  { src: sul3, alt: '전통주 이미지 3' },
  { src: sul4, alt: '전통주 이미지 4' },
  { src: sul5, alt: '전통주 이미지 5' },
  { src: sul6, alt: '전통주 이미지 6' },
  { src: sul7, alt: '전통주 이미지 7' },
  { src: sul8, alt: '전통주 이미지 8' },
];

const HomeImageSliderSection: React.FC = () => {
  // 끊김 없는 무한 루프를 위해 이미지 배열을 두 배로 복사
  const duplicatedImages = [...SLIDER_IMAGES, ...SLIDER_IMAGES];

  return (
    <section
      className="relative w-full overflow-hidden pt-[220px] md:pt-[380px] pb-5 min-h-[380px] md:min-h-[600px] bg-center bg-no-repeat bg-[length:140%_auto] md:bg-cover"
      style={{
        backgroundImage: `url(${backgroundImg})`,
      }}
    >
      {/* 헤드라이너 이미지 (중앙 배치) */}
      <div className="absolute top-[140px] md:top-[180px] left-1/2 -translate-x-1/2 w-full flex justify-center px-6 z-10">
        <img 
          src={headlinerImg} 
          alt="유망주 헤드라이너" 
          className="w-[460px] max-w-[98%] md:w-[840px] h-auto drop-shadow-sm" 
        />
      </div>
      {/* 슬라이더 트랙 */}
      <div className="relative w-full overflow-hidden">
        <div
          className="flex gap-4 w-max"
          style={{
            animation: 'homeSectionMarquee 28s linear infinite',
            willChange: 'transform',
          }}
        >
          {duplicatedImages.map((item, index) => (
            <div
              key={index}
              className="shrink-0 w-[160px] h-[110px] md:w-[280px] md:h-[180px] rounded-2xl overflow-hidden shadow-[0_6px_16px_rgba(0,0,0,0.2)] md:shadow-[0_8px_24px_rgba(0,0,0,0.25)] transition-transform duration-[400ms] ease-in-out"
              onMouseEnter={(e) => { (e.currentTarget as HTMLDivElement).style.transform = 'scale(1.04)'; }}
              onMouseLeave={(e) => { (e.currentTarget as HTMLDivElement).style.transform = 'scale(1)'; }}
            >
              <img
                src={item.src}
                alt={item.alt}
                className="w-full h-full object-cover object-center block"
                loading="lazy"
              />
            </div>
          ))}
        </div>
      </div>

      {/* 애니메이션 키프레임 — 고유한 이름으로 다른 컴포넌트와 충돌 방지 */}
      <style>{`
        @keyframes homeSectionMarquee {
          from { transform: translateX(0); }
          to   { transform: translateX(-50%); }
        }
      `}</style>
    </section>
  );
};

export default HomeImageSliderSection;

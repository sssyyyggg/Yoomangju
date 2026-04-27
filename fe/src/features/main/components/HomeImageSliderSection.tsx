import React from 'react';

// 배경 이미지는 public 폴더에 복사하거나 import 사용
// 현재 구조에 맞게 직접 import
import backgroundImg from '@/assets/images/homeImage/background.png';
import sul1 from '@/assets/images/homeImage/sul1.jpg';
import sul2 from '@/assets/images/homeImage/sul2.jpg';
import sul3 from '@/assets/images/homeImage/sul3.jpg';
import sul4 from '@/assets/images/homeImage/sul4.jpg';
import sul5 from '@/assets/images/homeImage/sul5.jpg';
import sul6 from '@/assets/images/homeImage/sul6.jpg';
import sul7 from '@/assets/images/homeImage/sul7.jpg';
import sul8 from '@/assets/images/homeImage/sul8.jpg';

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
      style={{
        position: 'relative',
        width: '100%',
        overflow: 'hidden',
        // 중간 섹션 범위(세로 높이)를 대폭 늘려서 배경 이미지가 웅장하게 보이도록 설정
        backgroundImage: `url(${backgroundImg})`,
        backgroundSize: 'cover',
        backgroundPosition: 'center center',
        backgroundRepeat: 'no-repeat',
        // 슬라이더를 최하단에 가깝게 배치하기 위해 paddingTop을 대폭 늘립니다.
        paddingTop: '400px',
        paddingBottom: '20px',
        minHeight: '600px',
      }}
    >
      {/* 슬라이더 트랙 */}
      <div
        style={{
          position: 'relative',
          width: '100%',
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            display: 'flex',
            gap: '16px',
            width: 'max-content',
            animation: 'homeSectionMarquee 28s linear infinite',
            willChange: 'transform',
          }}
        >
          {duplicatedImages.map((item, index) => (
            <div
              key={index}
              style={{
                flexShrink: 0,
                width: '240px',
                // 세로 길이를 기존 h-80(320px)에서 절반 수준으로 줄임
                height: '160px',
                borderRadius: '16px',
                overflow: 'hidden',
                boxShadow: '0 8px 24px rgba(0,0,0,0.25)',
                transition: 'transform 0.4s ease',
              }}
              onMouseEnter={(e) => { (e.currentTarget as HTMLDivElement).style.transform = 'scale(1.04)'; }}
              onMouseLeave={(e) => { (e.currentTarget as HTMLDivElement).style.transform = 'scale(1)'; }}
            >
              <img
                src={item.src}
                alt={item.alt}
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'cover',
                  objectPosition: 'center',
                  display: 'block',
                }}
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

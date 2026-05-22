import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import nurukImg from '@/assets/icon/nuruk.webp';
import speechBubbleImg from '@/assets/images/homeImage/speech_bubble.webp';
import { useAuthUser } from '@/features/auth/hooks';

const BottomCharacterSection: React.FC = () => {
  const [isHovered, setIsHovered] = useState(false);
  const navigate = useNavigate();
  const { data: user } = useAuthUser({ enabled: false });

  const handleCharacterClick = () => {
    if (user) {
      navigate('/chatbot');
    } else {
      navigate('/login');
    }
  };

  return (
    <section className="relative w-full bg-white overflow-hidden flex flex-col items-center justify-start pt-20 pb-0 min-h-[480px]">
      {/* 텍스트 메시지 영역 */}
      <div className="text-center z-10 relative mb-10 px-6">
        <h3
          className="font-bold text-[#3a2010] mb-3 leading-[1.4] break-keep"
          style={{ fontSize: 'clamp(1.25rem, 3vw, 1.875rem)' }}
        >
          대한민국 전통주의 달인이<br />되는 그날까지
        </h3>
        <p className="text-base text-[#8b7355] tracking-[0.02em]">
          지금 바로 유망주와 함께해요
        </p>
      </div>

      {/* 캐릭터 + 반원 배경 래퍼 */}
      <div className="relative w-full flex justify-center items-end h-[320px]">
        {/* 반원 배경 도형 — 하단 중앙에서 솟아오르는 형태 */}
        <div
          className="absolute bottom-0 left-1/2 -translate-x-1/2 w-[600px] h-[300px] bg-[#F0E8DC] z-0"
          style={{ borderRadius: '300px 300px 0 0' }}
        />

        {/* 캐릭터 영역 (말풍선을 위해 relative 컨테이너 사용) */}
        <div className="relative z-[1] mb-0">
          {/* 말풍선 이미지 — 호버 시 표시 */}
          <div 
            className={`absolute -top-24 -left-20 w-[160px] transition-all duration-300 pointer-events-none ${
              isHovered ? 'opacity-100 translate-y-0 scale-100' : 'opacity-0 translate-y-4 scale-90'
            }`}
          >
            <img 
              src={speechBubbleImg} 
              alt="말풍선" 
              className="w-full h-auto drop-shadow-md animate-[softBounce_2s_infinite]" 
            />
          </div>

          {/* 누룩이 캐릭터 */}
          <img
            src={nurukImg}
            alt="유망주 마스코트 누룩이"
            className="w-[200px] h-auto object-contain transition-transform duration-300 ease-in-out cursor-pointer"
            style={{ 
              filter: 'drop-shadow(0 8px 24px rgba(0,0,0,0.12))',
              transform: isHovered ? 'scale(1.05)' : 'scale(1)'
            }}
            onClick={handleCharacterClick}
            onMouseEnter={() => setIsHovered(true)}
            onMouseLeave={() => setIsHovered(false)}
          />
        </div>
      </div>
    </section>
  );
};

export default BottomCharacterSection;

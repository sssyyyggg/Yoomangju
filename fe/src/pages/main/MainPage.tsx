import React from 'react';
import AppHeader from '@/shared/components/layout/AppHeader';
import TopHeadlineSection from '@/features/main/components/TopHeadlineSection';
import HomeImageSliderSection from '@/features/main/components/HomeImageSliderSection';
import BottomCharacterSection from '@/features/main/components/BottomCharacterSection';

const MainPage: React.FC = () => {
  return (
    <div className="flex flex-col min-h-screen w-full bg-white">
      {/* 공통 상단 네비게이션 헤더 */}
      <AppHeader />

      {/* 메인 본문: 3개 섹션이 위→아래 순서로 나열됨 */}
      <main className="flex flex-col flex-1 w-full">
        {/* 1. 상단 헤드라인 */}
        <TopHeadlineSection />

        {/* 2. 중단 이미지 슬라이더 */}
        <HomeImageSliderSection />

        {/* 3. 하단 캐릭터 */}
        <BottomCharacterSection />
      </main>

      {/* 푸터 */}
      <footer className="w-full bg-[#FAF6F0] py-7 px-4 text-center text-[#9a7a55] text-sm">
        <p>© 2026 유망주. All rights reserved.</p>
      </footer>
    </div>
  );
};

export default MainPage;

import React from 'react';
import AppHeader from '@/shared/components/layout/AppHeader';
import TopHeadlineSection from '@/features/main/components/TopHeadlineSection';
import HomeImageSliderSection from '@/features/main/components/HomeImageSliderSection';
import BottomCharacterSection from '@/features/main/components/BottomCharacterSection';

const MainPage: React.FC = () => {
  return (
    // position: static(기본)인 block 컨테이너. absolute 자식이 없으므로 섹션들이 순서대로 쌓임.
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        minHeight: '100vh',
        width: '100%',
        backgroundColor: '#ffffff',
      }}
    >
      {/* 공통 상단 네비게이션 헤더 */}
      <AppHeader />

      {/* 메인 본문: 3개 섹션이 위→아래 순서로 나열됨 */}
      <main style={{ display: 'flex', flexDirection: 'column', flex: 1, width: '100%' }}>
        {/* 1. 상단 헤드라인 */}
        <TopHeadlineSection />

        {/* 2. 중단 이미지 슬라이더 */}
        <HomeImageSliderSection />

        {/* 3. 하단 캐릭터 */}
        <BottomCharacterSection />
      </main>

      {/* 푸터 */}
      <footer
        style={{
          width: '100%',
          backgroundColor: '#FAF6F0',
          padding: '28px 16px',
          textAlign: 'center',
          color: '#9a7a55',
          fontSize: '14px',
        }}
      >
        <p>© 2026 유망주. All rights reserved.</p>
      </footer>
    </div>
  );
};

export default MainPage;

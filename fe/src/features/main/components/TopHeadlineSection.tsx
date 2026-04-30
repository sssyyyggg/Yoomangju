import React from 'react';
import backgroundTop from '@/assets/images/homeImage/backgroundTop.png';

const TopHeadlineSection: React.FC = () => {
  return (
    <section
      style={{
        position: 'relative',
        width: '100%',
        backgroundImage: `linear-gradient(to bottom, rgba(255, 255, 255, 0) 0%, rgba(255, 255, 255, 1) 100%), url(${backgroundTop})`,
        backgroundSize: 'cover',
        backgroundPosition: 'center',
        backgroundRepeat: 'no-repeat',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '120px 24px',
      }}
    >
      <div
        style={{
          maxWidth: '900px',
          width: '100%',
          textAlign: 'center',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: '20px',
        }}
      >
        {/* 장식 라인 */}
        <div
          style={{
            width: '48px',
            height: '4px',
            backgroundColor: '#C4956A',
            borderRadius: '99px',
            opacity: 0.65,
            marginBottom: '12px',
          }}
        />

        <h1
          style={{
            fontSize: 'clamp(2rem, 5vw, 3.5rem)',
            fontWeight: 900,
            color: '#3a2010',
            lineHeight: 1.3,
            letterSpacing: '-0.03em',
            wordBreak: 'keep-all',
            margin: 0,
          }}
        >
          우리나라 방방곡곡,<br /> 숨겨진 명주를 찾아서
        </h1>

        <p
          style={{
            fontSize: '1.125rem',
            fontWeight: 500,
            color: '#8b7355',
            opacity: 0.85,
            letterSpacing: '0.04em',
            marginTop: '8px',
          }}
        >
          대한민국 전통주의 모든 것, 유망주
        </p>
      </div>
    </section>
  );
};

export default TopHeadlineSection;

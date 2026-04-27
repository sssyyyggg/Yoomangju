import React from 'react';
import nurukImg from '@/assets/icon/nuruk.png';

const BottomCharacterSection: React.FC = () => {
  return (
    <section
      style={{
        position: 'relative',
        width: '100%',
        backgroundColor: '#ffffff',
        // overflow hidden으로 반원이 섹션 밖으로 넘치는 것 방지
        overflow: 'hidden',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'flex-start',
        paddingTop: '80px',
        paddingBottom: '0px', // 반원이 섹션 하단까지 딱 맞게 채움
        minHeight: '480px',
      }}
    >
      {/* 텍스트 메시지 영역 */}
      <div
        style={{
          textAlign: 'center',
          zIndex: 10,
          position: 'relative',
          marginBottom: '40px',
          padding: '0 24px',
        }}
      >
        <h3
          style={{
            fontSize: 'clamp(1.25rem, 3vw, 1.875rem)',
            fontWeight: 700,
            color: '#3a2010',
            marginBottom: '12px',
            lineHeight: 1.4,
            wordBreak: 'keep-all',
          }}
        >
          대한민국 전통주의 달인이<br />되는 그날까지
        </h3>
        <p
          style={{
            fontSize: '1rem',
            color: '#8b7355',
            letterSpacing: '0.02em',
          }}
        >
          지금 바로 유망주와 함께해요
        </p>
      </div>

      {/* 캐릭터 + 반원 배경 래퍼 */}
      <div
        style={{
          position: 'relative',
          width: '100%',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'flex-end',
          // 반원이 잘 보이도록 넉넉한 높이 확보
          height: '320px',
        }}
      >
        {/* 반원 배경 도형 — 하단 중앙에서 솟아오르는 형태 */}
        <div
          style={{
            position: 'absolute',
            bottom: 0,
            left: '50%',
            transform: 'translateX(-50%)',
            width: '600px',
            height: '300px',
            // 하단 절반만 원으로 만들어 반원 효과
            borderRadius: '300px 300px 0 0',
            backgroundColor: '#F0E8DC',
            zIndex: 0,
          }}
        />

        {/* 누룩이 캐릭터 — 반원 위에 올라타도록 z-index 높게 */}
        <img
          src={nurukImg}
          alt="유망주 마스코트 누룩이"
          style={{
            position: 'relative',
            zIndex: 1,
            width: '200px',
            height: 'auto',
            objectFit: 'contain',
            // 캐릭터 하단이 섹션 바닥에 맞도록
            marginBottom: '0px',
            filter: 'drop-shadow(0 8px 24px rgba(0,0,0,0.12))',
            transition: 'transform 0.3s ease',
          }}
          onMouseEnter={(e) => { (e.currentTarget as HTMLImageElement).style.transform = 'scale(1.05)'; }}
          onMouseLeave={(e) => { (e.currentTarget as HTMLImageElement).style.transform = 'scale(1)'; }}
        />
      </div>
    </section>
  );
};

export default BottomCharacterSection;

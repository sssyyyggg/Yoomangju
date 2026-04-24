import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import logoImg from '@/assets/images/logo.png';

// ─────────────────────────────────────────────
// 네비게이션 메뉴 항목 정의
// ─────────────────────────────────────────────
interface NavItem {
  label: string;
  path: string;
  key: string;
}

const NAV_ITEMS: NavItem[] = [
  { label: '챗봇 서비스',    path: '/chatbot',       key: 'chatbot'      },
  { label: '레시피 조회',    path: '/recipes',       key: 'recipes'      },
  { label: '양조일지',       path: '/brewing-journal', key: 'brewing'    },
  { label: '발효시뮬레이션', path: '/simulation',    key: 'simulation'   },
];

// ─────────────────────────────────────────────
// AppHeader 컴포넌트
// ─────────────────────────────────────────────
const AppHeader: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [hoveredKey, setHoveredKey] = useState<string | null>(null);

  const isActive = (path: string) => location.pathname === path;

  return (
    <>
      {/* 글로벌 스타일 주입 */}
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700&display=swap');

        .app-header-nav-item::after {
          content: '';
          position: absolute;
          bottom: -2px;
          left: 50%;
          transform: translateX(-50%);
          width: 0;
          height: 2px;
          background: #3d2c1e;
          border-radius: 2px;
          transition: width 0.25s cubic-bezier(0.4, 0, 0.2, 1);
        }
        .app-header-nav-item:hover::after,
        .app-header-nav-item.active::after {
          width: 100%;
        }
        .app-header-profile-btn:hover {
          background: #f5f0eb !important;
        }
        .app-header-logo:hover {
          opacity: 0.8;
        }

        /* ── 반응형 스타일 (헤더 축소) ── */
        @media (max-width: 768px) {
          .app-header-inner {
            padding: 0 16px !important;
          }
          .app-header-logo img {
            height: 30px !important;
          }
          .app-header-nav {
            gap: 2px !important;
          }
          .app-header-nav-item {
            padding: 6px 10px !important;
            fontSize: 13px !important;
          }
          .app-header-profile-btn {
            width: 32px !important;
            height: 32px !important;
          }
          .app-header-profile-btn svg {
            width: 16px !important;
            height: 16px !important;
          }
        }

        @media (max-width: 480px) {
          .app-header-inner {
            padding: 0 8px !important;
          }
          .app-header-logo img {
            height: 26px !important;
          }
          .app-header-nav-item {
            padding: 4px 6px !important;
            fontSize: 11px !important;
            letterSpacing: -0.05em !important;
          }
          .app-header-profile-btn {
            width: 28px !important;
            height: 28px !important;
          }
        }
      `}</style>

      <header
        style={{
          position: 'sticky',
          top: 0,
          zIndex: 1000,
          width: '100%',
          height: '64px',
          backgroundColor: '#FAFAF8',
          borderBottom: '1px solid #EAE4DC',
          boxShadow: '0 1px 6px rgba(60, 40, 20, 0.06)',
          display: 'flex',
          alignItems: 'center',
          fontFamily: "'Noto Sans KR', sans-serif",
        }}
      >
        <div
          className="app-header-inner"
          style={{
            maxWidth: '1200px',
            width: '100%',
            margin: '0 auto',
            padding: '0 32px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          {/* ── 좌측: 로고 ── */}
          <button
            className="app-header-logo"
            onClick={() => navigate('/')}
            aria-label="홈으로 이동"
            style={{
              background: 'none',
              border: 'none',
              cursor: 'pointer',
              padding: '4px 0',
              display: 'flex',
              alignItems: 'center',
              transition: 'opacity 0.2s ease',
              flexShrink: 0,
            }}
          >
            <img
              src={logoImg}
              alt="서비스 로고"
              style={{
                height: '36px',
                width: 'auto',
                display: 'block',
                objectFit: 'contain',
              }}
            />
          </button>

          {/* ── 중앙: 네비게이션 메뉴 ── */}
          <nav
            role="navigation"
            className="app-header-nav"
            aria-label="주요 메뉴"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '48px', // 간격을 32px에서 48px로 더 확대
            }}
          >
            {NAV_ITEMS.map((item) => {
              const active = isActive(item.path);
              const hovered = hoveredKey === item.key;

              return (
                <button
                  key={item.key}
                  className={`app-header-nav-item${active ? ' active' : ''}`}
                  onClick={() => navigate(item.path)}
                  onMouseEnter={() => setHoveredKey(item.key)}
                  onMouseLeave={() => setHoveredKey(null)}
                  aria-current={active ? 'page' : undefined}
                  style={{
                    position: 'relative',
                    background: 'none',
                    border: 'none',
                    cursor: 'pointer',
                    padding: '8px 12px', // 간격이 넓어졌으므로 내부 패딩을 소폭 최적화
                    fontSize: '15px', // 폰트 사이즈를 소폭 키워 가독성 향상
                    fontWeight: active ? 700 : 500,
                    color: active
                      ? '#3d2c1e'
                      : hovered
                      ? '#3d2c1e'
                      : '#6b5a47',
                    letterSpacing: '-0.02em',
                    lineHeight: 1,
                    borderRadius: '8px',
                    transition: 'color 0.2s ease, background 0.2s ease',
                    backgroundColor: hovered && !active ? 'rgba(61, 44, 30, 0.04)' : 'transparent',
                    fontFamily: 'inherit',
                    whiteSpace: 'nowrap',
                  }}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>

          {/* ── 우측: 프로필 아이콘 ── */}
          <button
            className="app-header-profile-btn"
            onClick={() => navigate('/mypage')}
            aria-label="마이페이지"
            style={{
              background: 'none',
              border: '1.5px solid #DDD5CA',
              cursor: 'pointer',
              padding: 0,
              width: '38px',
              height: '38px',
              borderRadius: '50%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              transition: 'background 0.2s ease, border-color 0.2s ease',
              flexShrink: 0,
              color: '#5a4535',
            }}
          >
            {/* 사람 실루엣 아이콘 (SVG inline) */}
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="8" r="4" />
              <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" />
            </svg>
          </button>
        </div>
      </header>
    </>
  );
};

export default AppHeader;

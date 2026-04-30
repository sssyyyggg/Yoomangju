import React, { useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';

import { useAuthUser, useLogout } from '@/features/auth/hooks';
import logoImg from '@/assets/images/logo.png';

interface NavItem {
  label: string;
  path: string;
  key: string;
}

const NAV_ITEMS: NavItem[] = [
  { label: 'AI 챗봇 서비스', path: '/chatbot', key: 'chatbot' },
  { label: '레시피 조회', path: '/recipes', key: 'recipes' },
  { label: '양조일지', path: '/brewing-journal', key: 'brewing' },
  { label: '발효 시뮬레이션', path: '/simulation', key: 'simulation' },
];

const GUEST_LINKS = [
  { label: 'Login', path: '/login' },
  { label: 'Signup', path: '/signup' },
];

const AppHeader: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [hoveredKey, setHoveredKey] = useState<string | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const profileMenuRef = useRef<HTMLDivElement | null>(null);
  const { data: user } = useAuthUser();
  const logoutMutation = useLogout();

  const isActive = (path: string) => location.pathname === path;
  const showGuestLinks = !user;

  useEffect(() => {
    if (!menuOpen) {
      return;
    }

    const handleClickOutside = (event: MouseEvent) => {
      if (!profileMenuRef.current?.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);

    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [menuOpen]);

  const handleLogout = () => {
    logoutMutation.mutate(undefined, {
      onSuccess: () => {
        setMenuOpen(false);
      },
    });
  };

  const handleNavigate = (path: string) => {
    setMenuOpen(false);
    navigate(path);
  };

  return (
    <>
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

        @media (max-width: 768px) {
          .app-header-inner {
            padding: 0 16px !important;
          }

          .app-header-logo img {
            height: 30px !important;
          }

          .app-header-nav {
            gap: 6px !important;
          }

          .app-header-nav-item {
            padding: 6px 10px !important;
            font-size: 13px !important;
          }

          .app-header-profile-btn {
            min-width: 32px !important;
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
            font-size: 11px !important;
            letter-spacing: -0.05em !important;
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
            gap: '24px',
          }}
        >
          <button
            className="app-header-logo"
            onClick={() => handleNavigate('/')}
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

          <nav
            role="navigation"
            className="app-header-nav"
            aria-label="주요 메뉴"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '48px',
            }}
          >
            {NAV_ITEMS.map((item) => {
              const active = isActive(item.path);
              const hovered = hoveredKey === item.key;

              return (
                <button
                  key={item.key}
                  className={`app-header-nav-item${active ? ' active' : ''}`}
                  onClick={() => handleNavigate(item.path)}
                  onMouseEnter={() => setHoveredKey(item.key)}
                  onMouseLeave={() => setHoveredKey(null)}
                  aria-current={active ? 'page' : undefined}
                  style={{
                    position: 'relative',
                    background: 'none',
                    border: 'none',
                    cursor: 'pointer',
                    padding: '8px 12px',
                    fontSize: '15px',
                    fontWeight: active ? 700 : 500,
                    color: active ? '#3d2c1e' : hovered ? '#3d2c1e' : '#6b5a47',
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

          <div
            ref={profileMenuRef}
            style={{
              position: 'relative',
              display: 'flex',
              alignItems: 'center',
              gap: '12px',
              flexShrink: 0,
            }}
          >
            {showGuestLinks ? (
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                {GUEST_LINKS.map((link, index) => (
                  <React.Fragment key={link.path}>
                    {index > 0 ? <span style={{ color: '#c7b8a6' }}>|</span> : null}
                    <button
                      type="button"
                      onClick={() => handleNavigate(link.path)}
                      style={{
                        background: 'none',
                        border: 'none',
                        cursor: 'pointer',
                        color: '#6b5a47',
                        fontSize: '14px',
                        fontWeight: 600,
                        padding: '6px 0',
                      }}
                    >
                      {link.label}
                    </button>
                  </React.Fragment>
                ))}
              </div>
            ) : (
              <>
                <button
                  className="app-header-profile-btn"
                  onClick={() => setMenuOpen((prev) => !prev)}
                  aria-label="사용자 메뉴"
                  aria-expanded={menuOpen}
                  style={{
                    background: 'none',
                    border: '1.5px solid #DDD5CA',
                    cursor: 'pointer',
                    padding: '0 12px 0 0',
                    minWidth: '38px',
                    height: '38px',
                    borderRadius: '999px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '10px',
                    transition: 'background 0.2s ease, border-color 0.2s ease',
                    color: '#5a4535',
                  }}
                >
                  <span
                    style={{
                      width: '38px',
                      height: '38px',
                      borderRadius: '50%',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                    }}
                  >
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
                  </span>
                  <span
                    style={{
                      maxWidth: '110px',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      fontSize: '14px',
                      fontWeight: 600,
                    }}
                  >
                    {user.nickname}
                  </span>
                </button>

                {menuOpen ? (
                  <div
                    style={{
                      position: 'absolute',
                      top: 'calc(100% + 10px)',
                      right: 0,
                      minWidth: '220px',
                      borderRadius: '18px',
                      border: '1px solid #eadfce',
                      background: '#fffdf9',
                      boxShadow: '0 12px 30px rgba(66, 44, 20, 0.12)',
                      padding: '14px',
                    }}
                  >
                    <div
                      style={{
                        paddingBottom: '12px',
                        marginBottom: '12px',
                        borderBottom: '1px solid #f1e7d8',
                      }}
                    >
                      <p
                        style={{
                          margin: 0,
                          fontSize: '15px',
                          fontWeight: 700,
                          color: '#3d2c1e',
                        }}
                      >
                        {user.nickname}
                      </p>
                      <p
                        style={{
                          margin: '4px 0 0',
                          fontSize: '13px',
                          color: '#8c7762',
                          wordBreak: 'break-all',
                        }}
                      >
                        {user.email}
                      </p>
                    </div>

                    <button
                      type="button"
                      onClick={handleLogout}
                      disabled={logoutMutation.isPending}
                      style={{
                        width: '100%',
                        border: 'none',
                        borderRadius: '12px',
                        background: '#f6ede2',
                        color: '#5c3d1e',
                        fontSize: '14px',
                        fontWeight: 700,
                        padding: '11px 14px',
                        cursor: logoutMutation.isPending ? 'default' : 'pointer',
                        opacity: logoutMutation.isPending ? 0.7 : 1,
                      }}
                    >
                      {logoutMutation.isPending ? '로그아웃 중...' : '로그아웃'}
                    </button>
                  </div>
                ) : null}
              </>
            )}
          </div>
        </div>
      </header>
    </>
  );
};

export default AppHeader;

import React, { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import clsx from "clsx";
import { Loader2, LogOut, Menu, X } from "lucide-react";

import logoImg from "@/assets/images/logo.png";
import { useAuthUser, useLogout } from "@/features/auth/hooks";

interface NavItem {
  label: string;
  path: string;
  key: string;
}

const NAV_ITEMS: NavItem[] = [
  { label: "AI 챗봇 서비스", path: "/chatbot", key: "chatbot" },
  { label: "레시피 조회", path: "/recipes", key: "recipes" },
  { label: "양조일지", path: "/brewing-journal", key: "brewing" },
  { label: "발효 시뮬레이션", path: "/simulation", key: "simulation" },
];

const GUEST_LINKS = [
  { label: "Login", path: "/login" },
  { label: "Signup", path: "/signup" },
];

const AppHeader: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { data: user } = useAuthUser();
  const logoutMutation = useLogout();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const isActive = (path: string) => location.pathname === path;
  const showGuestLinks = !user;

  const handleLogout = () => {
    logoutMutation.mutate();
  };

  const handleNavigate = (path: string) => {
    navigate(path);
    setDrawerOpen(false);
  };

  return (
    <>
      <header className="sticky top-0 z-[1000] flex h-16 w-full items-center border-b border-[#EAE4DC] bg-[#FAFAF8] font-['Noto_Sans_KR',sans-serif] shadow-[0_1px_6px_rgba(60,40,20,0.06)]">
        <div className="mx-auto flex w-full max-w-300 items-center justify-between gap-6 px-8 max-[768px]:px-4 max-[480px]:px-3">
          {/* 로고 (데스크탑·모바일 공통) */}
          <button
            className="flex shrink-0 cursor-pointer items-center py-1 transition-opacity duration-200 ease-[ease] hover:opacity-80"
            onClick={() => handleNavigate("/")}
            aria-label="홈으로 이동"
          >
            <img
              src={logoImg}
              alt="서비스 로고"
              className="block h-9 w-auto object-contain max-[768px]:h-7.5 max-[480px]:h-6.5"
            />
          </button>

          {/* ── 데스크탑 전용 nav ── */}
          <nav
            role="navigation"
            aria-label="주요 메뉴"
            className="flex items-center gap-12 max-[768px]:hidden"
          >
            {NAV_ITEMS.map((item) => {
              const active = isActive(item.path);
              return (
                <button
                  key={item.key}
                  className={clsx(
                    "relative cursor-pointer whitespace-nowrap rounded-lg px-3 py-2 text-[15px] leading-none tracking-[-0.02em] transition-[color,background] duration-200 ease-[ease]",
                    "after:absolute after:-bottom-0.5 after:left-1/2 after:h-0.5 after:w-0 after:-translate-x-1/2 after:rounded-sm after:bg-[#3d2c1e] after:transition-[width] after:duration-250 after:ease-in-out",
                    active
                      ? "font-bold text-[#3d2c1e] after:w-full"
                      : "font-medium text-[#6b5a47] hover:bg-[rgba(61,44,30,0.04)] hover:text-[#3d2c1e] hover:after:w-full"
                  )}
                  onClick={() => handleNavigate(item.path)}
                  aria-current={active ? "page" : undefined}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>

          {/* ── 데스크탑 전용 우측 버튼 영역 ── */}
          <div className="relative flex shrink-0 items-center gap-3 max-[768px]:hidden">
            {showGuestLinks ? (
              <div className="flex items-center gap-2.5">
                {GUEST_LINKS.map((link, index) => (
                  <React.Fragment key={link.path}>
                    {index > 0 ? <span className="text-[#c7b8a6]">|</span> : null}
                    <button
                      type="button"
                      onClick={() => handleNavigate(link.path)}
                      className="cursor-pointer py-1.5 text-sm font-semibold text-[#6b5a47]"
                    >
                      {link.label}
                    </button>
                  </React.Fragment>
                ))}
              </div>
            ) : (
              <>
                <button
                  className="flex h-9.5 min-w-9.5 cursor-pointer items-center justify-center gap-2.5 rounded-full border-[1.5px] border-[#DDD5CA] pr-3 text-[#5a4535] transition-[background,border-color] duration-200 ease-[ease] hover:bg-[#f5f0eb]"
                  onClick={() => handleNavigate("/mypage")}
                  aria-label="마이페이지로 이동"
                >
                  <span className="flex size-9.5 items-center justify-center rounded-full">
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
                  <span className="max-w-27.5 overflow-hidden text-ellipsis whitespace-nowrap text-sm font-semibold">
                    {user.nickname}
                  </span>
                </button>

                <button
                  type="button"
                  onClick={handleLogout}
                  disabled={logoutMutation.isPending}
                  aria-label="로그아웃"
                  className="flex h-9.5 min-w-9.5 cursor-pointer items-center justify-center gap-2.5 rounded-full border-[1.5px] border-[#DDD5CA] text-[#5a4535] transition-[background,border-color] duration-200 ease-[ease] hover:bg-[#f5f0eb] disabled:cursor-default disabled:opacity-70"
                >
                  <span className="flex size-9.5 items-center justify-center rounded-full">
                    {logoutMutation.isPending ? (
                      <Loader2 className="w-4 animate-spin" />
                    ) : (
                      <LogOut className="w-4" />
                    )}
                  </span>
                </button>
              </>
            )}
          </div>

          {/* ── 모바일 전용 우측 영역 (768px 이하에서만 표시) ── */}
          <div className="hidden max-[768px]:flex items-center gap-2">
            {/* 햄버거 버튼 */}
            <button
              type="button"
              onClick={() => setDrawerOpen(true)}
              aria-label="메뉴 열기"
              className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg text-[#5a4535] transition-colors hover:bg-[#f5f0eb]"
            >
              <Menu size={22} />
            </button>
          </div>
        </div>
      </header>

      {/* ── 모바일 드로어 오버레이 ── */}
      {drawerOpen && (
        <div
          className="fixed inset-0 z-[1100] bg-black/40 backdrop-blur-[2px] max-[768px]:block hidden"
          onClick={() => setDrawerOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* ── 모바일 드로어 본체 (좌측에서 슬라이드인) ── */}
      <div
        className={clsx(
          "fixed top-0 left-0 z-[1200] h-full w-[72vw] max-w-[280px] bg-[#FAFAF8] shadow-[4px_0_24px_rgba(60,40,20,0.12)] transition-transform duration-300 ease-in-out hidden max-[768px]:flex flex-col",
          drawerOpen ? "translate-x-0" : "-translate-x-full"
        )}
        role="dialog"
        aria-label="모바일 메뉴"
      >
        {/* 드로어 헤더 */}
        <div className="flex items-center justify-between border-b border-[#EAE4DC] px-5 py-4">
          <img src={logoImg} alt="서비스 로고" className="h-7 w-auto object-contain" />
          <button
            type="button"
            onClick={() => setDrawerOpen(false)}
            aria-label="메뉴 닫기"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-[#6b5a47] hover:bg-[#f0ebe4]"
          >
            <X size={20} />
          </button>
        </div>

        {/* 드로어 메뉴 항목 */}
        <nav className="flex flex-col gap-1 px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const active = isActive(item.path);
            return (
              <button
                key={item.key}
                onClick={() => handleNavigate(item.path)}
                aria-current={active ? "page" : undefined}
                className={clsx(
                  "flex w-full cursor-pointer items-center rounded-xl px-4 py-3.5 text-left text-[15px] font-medium tracking-[-0.01em] transition-colors duration-150",
                  active
                    ? "bg-[#f0e8dc] font-bold text-[#3d2c1e]"
                    : "text-[#6b5a47] hover:bg-[#f5f0eb] hover:text-[#3d2c1e]"
                )}
              >
                {item.label}
              </button>
            );
          })}
        </nav>

        {/* 드로어 하단 (사용자 정보 및 로그아웃) */}
        <div className="mt-auto border-t border-[#EAE4DC] px-4 py-5 flex flex-col gap-3">
          {showGuestLinks ? (
            <div className="flex justify-center gap-4">
              {GUEST_LINKS.map((link) => (
                <button
                  key={link.path}
                  type="button"
                  onClick={() => handleNavigate(link.path)}
                  className="cursor-pointer py-1.5 text-sm font-semibold text-[#6b5a47] hover:opacity-80"
                >
                  {link.label}
                </button>
              ))}
            </div>
          ) : (
            <>
              {/* 사용자 정보 바 */}
              <button
                className="flex w-full items-center gap-3 rounded-xl border border-[#DDD5CA] px-4 py-3 text-[#5a4535] transition-colors hover:bg-[#f5f0eb]"
                onClick={() => handleNavigate("/mypage")}
                aria-label="마이페이지로 이동"
              >
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#f0e8dc]">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="18"
                    height="18"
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
                </div>
                <span className="flex-1 text-left text-[15px] font-semibold">{user.nickname}</span>
              </button>

              {/* 로그아웃 버튼 */}
              <button
                type="button"
                onClick={handleLogout}
                disabled={logoutMutation.isPending}
                className="flex w-full cursor-pointer items-center justify-center gap-2 rounded-xl bg-[#f5f0eb] px-4 py-3 text-[14px] font-medium text-[#9a7a60] transition-colors hover:bg-[#e8decb] disabled:opacity-60"
              >
                {logoutMutation.isPending ? (
                  <Loader2 className="w-4 animate-spin" />
                ) : (
                  <LogOut className="w-4" />
                )}
                로그아웃
              </button>
            </>
          )}
        </div>
      </div>

      {/* ── 모바일 전용 화면 하단 고정 바 ── */}
      {/* <div className="fixed bottom-0 left-0 w-full bg-[#FAFAF8] border-t border-[#EAE4DC] p-3 flex items-center justify-between z-[900] shadow-[0_-4px_12px_rgba(0,0,0,0.04)] md:hidden">
        {showGuestLinks ? (
          <div className="flex w-full justify-center gap-8">
            {GUEST_LINKS.map((link) => (
              <button
                key={link.path}
                type="button"
                onClick={() => handleNavigate(link.path)}
                className="cursor-pointer py-2 text-[15px] font-bold text-[#6b5a47] hover:text-[#3d2c1e]"
              >
                {link.label}
              </button>
            ))}
          </div>
        ) : (
          <>
            <button
              className="flex flex-1 items-center gap-2.5 rounded-full border border-[#DDD5CA] px-4 py-2 text-[#5a4535] transition-colors hover:bg-[#f5f0eb] mr-3"
              onClick={() => handleNavigate("/mypage")}
              aria-label="마이페이지로 이동"
            >
              <div className="flex h-7 w-7 items-center justify-center rounded-full bg-[#f0e8dc]">
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  width="16" height="16"
                  viewBox="0 0 24 24"
                  fill="none" stroke="currentColor"
                  strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
                >
                  <circle cx="12" cy="8" r="4" />
                  <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" />
                </svg>
              </div>
              <span className="overflow-hidden text-ellipsis whitespace-nowrap text-[14px] font-bold">
                {user.nickname}
              </span>
            </button>

            <button
              type="button"
              onClick={handleLogout}
              disabled={logoutMutation.isPending}
              className="flex shrink-0 items-center justify-center gap-2 rounded-full bg-[#f5f0eb] px-4 py-2.5 text-[13px] font-bold text-[#9a7a60] transition-colors hover:bg-[#e8decb] disabled:opacity-60"
            >
              {logoutMutation.isPending ? (
                <Loader2 className="w-4 animate-spin" />
              ) : (
                <LogOut className="w-4" />
              )}
              로그아웃
            </button>
          </>
        )}
      </div> */}
    </>
  );
};

export default AppHeader;

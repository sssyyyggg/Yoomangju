import React from "react";
import { useLocation, useNavigate } from "react-router-dom";
import clsx from "clsx";
import { Loader2, LogOut } from "lucide-react";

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

  const isActive = (path: string) => location.pathname === path;
  const showGuestLinks = !user;

  const handleLogout = () => {
    logoutMutation.mutate();
  };

  const handleNavigate = (path: string) => {
    navigate(path);
  };

  return (
    <header className="sticky top-0 z-1000 flex h-16 w-full items-center border-b border-[#EAE4DC] bg-[#FAFAF8] font-['Noto_Sans_KR',sans-serif] shadow-[0_1px_6px_rgba(60,40,20,0.06)]">
      <div className="mx-auto flex w-full max-w-300 items-center justify-between gap-6 px-8 max-[768px]:px-4 max-[480px]:px-2">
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

        <nav
          role="navigation"
          aria-label="주요 메뉴"
          className="flex items-center gap-12 max-[768px]:gap-1.5"
        >
          {NAV_ITEMS.map((item) => {
            const active = isActive(item.path);

            return (
              <button
                key={item.key}
                className={clsx(
                  "relative cursor-pointer whitespace-nowrap rounded-lg px-3 py-2 text-[15px] leading-none tracking-[-0.02em] transition-[color,background] duration-200 ease-[ease]",
                  "after:absolute after:-bottom-0.5 after:left-1/2 after:h-0.5 after:w-0 after:-translate-x-1/2 after:rounded-sm after:bg-[#3d2c1e] after:transition-[width] after:duration-250 after:ease-in-out",
                  "max-[768px]:px-2.5 max-[768px]:py-1.5 max-[768px]:text-[13px]",
                  "max-[480px]:px-1.5 max-[480px]:py-1 max-[480px]:text-[11px] max-[480px]:tracking-tighter",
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

        <div className="relative flex shrink-0 items-center gap-3">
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
                className="flex h-9.5 min-w-9.5 cursor-pointer items-center justify-center gap-2.5 rounded-full border-[1.5px] border-[#DDD5CA] pr-3 text-[#5a4535] transition-[background,border-color] duration-200 ease-[ease] hover:bg-[#f5f0eb] max-[768px]:h-8 max-[768px]:min-w-8"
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
                    className="max-[768px]:size-4"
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
                className="flex h-9.5 min-w-9.5 cursor-pointer items-center justify-center gap-2.5 rounded-full border-[1.5px] border-[#DDD5CA] text-[#5a4535] transition-[background,border-color] duration-200 ease-[ease] hover:bg-[#f5f0eb] disabled:cursor-default disabled:opacity-70 max-[768px]:h-8 max-[768px]:min-w-8"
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
      </div>
    </header>
  );
};

export default AppHeader;

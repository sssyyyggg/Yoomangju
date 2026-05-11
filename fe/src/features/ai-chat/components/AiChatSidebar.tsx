import liquorSvg from "@/assets/icon/liquor.svg";
import { useAuthUser } from "@/features/auth/hooks";
import type { ChatRoom } from "@/features/ai-chat/types";
import { Home, MessageCirclePlus, PanelLeftClose, Settings } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { twMerge } from "tailwind-merge";

type AiChatSidebarProps = {
  rooms: ChatRoom[];
  activeSessionId: string | null;
  isLoading: boolean;
  onSelectRoom: (sessionId: string) => void;
  onCreateRoom: () => void;
  onToggleSidebar: () => void;
};

function AiChatSidebar({
  rooms,
  activeSessionId,
  isLoading,
  onSelectRoom,
  onCreateRoom,
  onToggleSidebar,
}: AiChatSidebarProps) {
  const navigate = useNavigate();
  const { data: user } = useAuthUser();
  const isAuthenticated = !!user;
  const userInitial = user?.nickname.slice(0, 1).toUpperCase() ?? "G";

  return (
    <aside className="fixed inset-y-0 left-0 z-30 flex h-screen w-[320px] flex-col border-r border-[#e9dfd5] bg-white/94 backdrop-blur-xl">
      <div className="flex shrink-0 items-center justify-between px-7 pb-6 pt-4">
        <div className="grid size-12 place-items-center rounded-2xl text-um-chocoBrown">
          <img src={liquorSvg} alt="전통주 아이콘" className="size-6" />
        </div>

        <button
          type="button"
          onClick={onToggleSidebar}
          className="grid size-7 place-items-center rounded-2xl text-um-lilacAsh transition hover:bg-um-rice hover:text-um-chocoBrown"
          aria-label="사이드바 닫기"
        >
          <PanelLeftClose className="size-6 stroke-[1.7]" />
        </button>
      </div>

      <div className="min-h-0 flex-1 overflow-hidden px-4 pb-4">
        <div className="flex h-full min-h-0 flex-col rounded-[28px] bg-white">
          <div className="shrink-0 px-3 pb-4">
            <div className="mb-6">
              <p className="mb-4 title6 text-um-lilacAsh">메뉴</p>
              <div>
                <button
                  type="button"
                  onClick={onCreateRoom}
                  className={twMerge(
                    "flex w-full items-center gap-3 rounded-2xl px-3 py-2 text-left text-um-chocoBrown transition hover:bg-um-rice",
                    !activeSessionId && "bg-um-rice"
                  )}
                >
                  <MessageCirclePlus className="size-5 stroke-[1.8]" />
                  <span className="body2">새 대화</span>
                </button>

                <button
                  type="button"
                  className="flex w-full items-center gap-3 rounded-2xl px-3 py-2 text-left text-um-chocoBrown transition hover:bg-um-rice"
                  onClick={() => navigate("/")}
                >
                  <Home className="size-5 stroke-[1.8]" />
                  <span className="body2">홈으로</span>
                </button>
              </div>
            </div>

            <p className="title6 text-um-lilacAsh">최근 대화</p>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto px-3">
            <div className="pb-4">
              {isLoading && (
                <div className="space-y-2 px-2">
                  <div className="h-10 animate-pulse rounded-3xl bg-um-rice" />
                  <div className="h-10 animate-pulse rounded-3xl bg-um-rice" />
                </div>
              )}

              {!isLoading && rooms.length === 0 && (
                <p className="px-5 py-3 body3 text-um-lilacAsh">아직 저장된 대화가 없습니다.</p>
              )}

              {rooms.map((room) => {
                const isActive = room.sessionId === activeSessionId;

                return (
                  <button
                    key={room.sessionId}
                    type="button"
                    onClick={() => onSelectRoom(room.sessionId)}
                    className={twMerge(
                      "w-full rounded-3xl px-5 py-2.5 text-left body2 transition",
                      isActive
                        ? "bg-[#f4e9dd] text-um-txtblack"
                        : "text-um-txtblack hover:bg-um-rice"
                    )}
                  >
                    <p className="truncate">{room.title || "제목 없는 대화"}</p>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      <div className="shrink-0 border-t border-[#e9dfd5] bg-white px-7 py-5">
        <div className="relative overflow-hidden rounded-3xl">
          <div
            className={twMerge(
              "flex items-center gap-3 transition",
              !isAuthenticated && "blur-[3px]"
            )}
          >
            <div className="grid size-12 place-items-center rounded-full border border-[#e7ddd0] bg-[radial-gradient(circle_at_30%_30%,#fff,#efe6db)] text-um-lilacAsh">
              <span className="footnote3">{userInitial}</span>
            </div>

            <div className="min-w-0 flex-1">
              <p className="body3 truncate text-um-txtblack">
                {user?.nickname ?? "로그인이 필요합니다"}
              </p>
              <p className="footnote2 truncate text-um-lilacAsh">
                {user?.email ?? "로그인 후 AI 대화를 저장할 수 있습니다."}
              </p>
            </div>

            <button
              type="button"
              className="grid size-9 place-items-center rounded-full text-um-lilacAsh transition hover:bg-um-rice hover:text-um-chocoBrown"
              aria-label="마이페이지"
              onClick={() => navigate("/mypage")}
              disabled={!isAuthenticated}
            >
              <Settings className="size-4 stroke-[1.8]" />
            </button>
          </div>

          {!isAuthenticated ? (
            <div className="absolute inset-0 flex items-center justify-center rounded-3xl bg-white/70 px-4 text-center backdrop-blur-[2px]">
              <p className="body3 text-um-chocoBrown">
                로그인하면 AI 추천 대화를 이어서 볼 수 있습니다.
              </p>
            </div>
          ) : null}
        </div>
      </div>
    </aside>
  );
}

export default AiChatSidebar;

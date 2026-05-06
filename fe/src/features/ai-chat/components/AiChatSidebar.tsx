import liquorSvg from "@/assets/icon/liquor.svg";
import { useAuthUser } from "@/features/auth/hooks";
import type { ChatRoom } from "@/features/ai-chat/types";
import { Home, MessageCirclePlus, PanelLeftClose, Settings } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { twMerge } from "tailwind-merge";

type AiChatSidebarProps = {
  rooms: ChatRoom[];
  activeRoomId: string;
  onSelectRoom: (roomId: string) => void;
  onCreateRoom: () => void;
  onToggleSidebar: () => void;
};

function AiChatSidebar({
  rooms,
  activeRoomId,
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
      <div className="flex shrink-0 items-center justify-between px-7 pb-6 pt-8">
        <div className="grid size-12 place-items-center rounded-2xl text-um-chocoBrown">
          <img src={liquorSvg} alt="전통주 아이콘" className="size-7" />
        </div>

        <button
          type="button"
          onClick={onToggleSidebar}
          className="grid size-11 place-items-center rounded-2xl text-um-lilacAsh transition hover:bg-um-rice hover:text-um-chocoBrown"
          aria-label="사이드바 닫기"
        >
          <PanelLeftClose className="size-6 stroke-[1.7]" />
        </button>
      </div>

      <div className="min-h-0 flex-1 overflow-hidden px-4 pb-4">
        <div className="flex h-full min-h-0 flex-col rounded-[28px] bg-white">
          <div className="shrink-0 px-3 pb-6">
            <div className="mb-8">
              <p className="mb-6 title6 text-um-lilacAsh">기능</p>
              <div className="space-y-3">
                <button
                  type="button"
                  onClick={onCreateRoom}
                  className="flex w-full items-center gap-3 rounded-2xl px-3 py-2 text-left text-um-chocoBrown transition hover:bg-um-rice"
                >
                  <MessageCirclePlus className="size-5 stroke-[1.8]" />
                  <span className="title5">새 채팅</span>
                </button>

                <button
                  type="button"
                  className="flex w-full items-center gap-3 rounded-2xl px-3 py-2 text-left text-um-chocoBrown transition hover:bg-um-rice"
                  onClick={() => navigate("/")}
                >
                  <Home className="size-5 stroke-[1.8]" />
                  <span className="title5">홈으로</span>
                </button>
              </div>
            </div>

            <p className="mb-4 title6 text-um-lilacAsh">대화 기록</p>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto px-3">
            <div className="space-y-2 pb-4">
              {rooms.map((room) => {
                const isActive = room.id === activeRoomId;

                return (
                  <button
                    key={room.id}
                    type="button"
                    onClick={() => onSelectRoom(room.id)}
                    className={twMerge(
                      "w-full rounded-3xl px-5 py-3 text-left body2 transition",
                      isActive
                        ? "bg-[#f4e9dd] text-um-txtblack"
                        : "text-um-txtblack hover:bg-um-rice"
                    )}
                  >
                    <p className="truncate">{room.title}</p>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      <div className="shrink-0 border-t border-[#e9dfd5] bg-white px-7 py-5">
        <div className="relative overflow-hidden rounded-[24px]">
          <div className={twMerge("flex items-center gap-3 transition", !isAuthenticated && "blur-[3px]")}>
            <div className="grid size-12 place-items-center rounded-full border border-[#e7ddd0] bg-[radial-gradient(circle_at_30%_30%,#fff,#efe6db)] text-um-lilacAsh">
              <span className="footnote3">{userInitial}</span>
            </div>

            <div className="min-w-0 flex-1">
              <p className="body3 truncate text-um-txtblack">{user?.nickname ?? "로그인 필요"}</p>
              <p className="footnote2 truncate text-um-lilacAsh">
                {user?.email ?? "회원 로그인 후 AI 챗을 이용할 수 있습니다."}
              </p>
            </div>

            <button
              type="button"
              className="grid size-9 place-items-center rounded-full text-um-lilacAsh transition hover:bg-um-rice hover:text-um-chocoBrown"
              aria-label="설정"
              disabled={!isAuthenticated}
            >
              <Settings className="size-4 stroke-[1.8]" />
            </button>
          </div>

          {!isAuthenticated ? (
            <div className="absolute inset-0 flex items-center justify-center rounded-[24px] bg-white/70 px-4 text-center backdrop-blur-[2px]">
              <p className="body3 text-um-chocoBrown">로그인 해야 AI 챗 활용이 가능합니다.</p>
            </div>
          ) : null}
        </div>
      </div>
    </aside>
  );
}

export default AiChatSidebar;

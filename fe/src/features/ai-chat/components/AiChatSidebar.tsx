import {
  Ellipsis,
  Home,
  LogOut,
  MessageCirclePlus,
  PanelLeftClose,
  Pencil,
  Trash2,
  UserRound,
} from "lucide-react";
import {
  type PointerEvent as ReactPointerEvent,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import { twMerge } from "tailwind-merge";

import nurukchat from "@/assets/images/nuruk_chat.webp";
import { CHAT_ROOM_TITLE_MAX_NON_SPACE_LENGTH } from "@/features/ai-chat/constants/chat";
import type { ChatRoom } from "@/features/ai-chat/types";
import {
  countNonSpaceCharacters,
  limitChatRoomTitle,
  validateChatRoomTitle,
} from "@/features/ai-chat/utils/chatValidation";
import { useAuthUser, useLogout } from "@/features/auth/hooks";

type AiChatSidebarProps = {
  rooms: ChatRoom[];
  activeSessionId: string | null;
  isLoading: boolean;
  onSelectRoom: (sessionId: string) => void;
  onPrefetchRoom: (sessionId: string) => void;
  onRenameRoom: (sessionId: string, title: string) => void;
  onDeleteRoom: (sessionId: string) => void;
  onCreateRoom: () => void;
  onToggleSidebar: () => void;
};

function AiChatSidebar({
  rooms,
  activeSessionId,
  isLoading,
  onSelectRoom,
  onPrefetchRoom,
  onRenameRoom,
  onDeleteRoom,
  onCreateRoom,
  onToggleSidebar,
}: AiChatSidebarProps) {
  const navigate = useNavigate();
  const { data: user } = useAuthUser();
  const logoutMutation = useLogout();
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const [editingRoomId, setEditingRoomId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState("");
  const [editingTitleError, setEditingTitleError] = useState<string | null>(null);
  const [actionMenuRoomId, setActionMenuRoomId] = useState<string | null>(null);
  const [deleteTargetRoom, setDeleteTargetRoom] = useState<ChatRoom | null>(null);
  const profileCardRef = useRef<HTMLDivElement | null>(null);
  const prefetchTimerRef = useRef<number | null>(null);
  const longPressTimerRef = useRef<number | null>(null);
  const didLongPressRef = useRef(false);
  const isAuthenticated = !!user;

  const clearPrefetchTimer = useCallback(() => {
    if (prefetchTimerRef.current === null) {
      return;
    }

    window.clearTimeout(prefetchTimerRef.current);
    prefetchTimerRef.current = null;
  }, []);

  const clearLongPressTimer = useCallback(() => {
    if (longPressTimerRef.current === null) {
      return;
    }

    window.clearTimeout(longPressTimerRef.current);
    longPressTimerRef.current = null;
  }, []);

  useEffect(() => {
    if (!isProfileOpen) {
      return;
    }

    const handlePointerDown = (event: PointerEvent) => {
      if (profileCardRef.current && !profileCardRef.current.contains(event.target as Node)) {
        setIsProfileOpen(false);
      }
    };

    document.addEventListener("pointerdown", handlePointerDown);

    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
    };
  }, [isProfileOpen]);

  useEffect(
    () => () => {
      clearPrefetchTimer();
      clearLongPressTimer();
    },
    [clearPrefetchTimer, clearLongPressTimer]
  );

  const handleLogout = () => {
    if (!isAuthenticated || logoutMutation.isPending) {
      return;
    }

    setIsProfileOpen(false);
    logoutMutation.mutate();
  };

  const handleNavigateMyPage = () => {
    setIsProfileOpen(false);
    navigate("/mypage");
  };

  const schedulePrefetchRoom = (sessionId: string) => {
    clearPrefetchTimer();
    prefetchTimerRef.current = window.setTimeout(() => {
      onPrefetchRoom(sessionId);
      prefetchTimerRef.current = null;
    }, 250);
  };

  const startEditingRoom = (room: ChatRoom) => {
    setDeleteTargetRoom(null);
    setActionMenuRoomId(null);
    setEditingRoomId(room.sessionId);
    setEditingTitle(limitChatRoomTitle(room.title));
    setEditingTitleError(null);
  };

  const finishEditingRoom = () => {
    if (!editingRoomId) {
      return;
    }

    const nextTitle = editingTitle.trim();
    const currentRoom = rooms.find((room) => room.sessionId === editingRoomId);
    const validationMessage = validateChatRoomTitle(nextTitle);

    if (validationMessage) {
      setEditingTitleError(validationMessage);
      return;
    }

    if (nextTitle && nextTitle !== currentRoom?.title) {
      onRenameRoom(editingRoomId, nextTitle);
    }

    setEditingRoomId(null);
    setEditingTitle("");
    setEditingTitleError(null);
  };

  const cancelEditingRoom = () => {
    setEditingRoomId(null);
    setEditingTitle("");
    setEditingTitleError(null);
  };

  const openDeleteConfirm = (room: ChatRoom) => {
    cancelEditingRoom();
    setActionMenuRoomId(null);
    setDeleteTargetRoom(room);
  };

  const startRoomLongPress = (room: ChatRoom, event: ReactPointerEvent<HTMLDivElement>) => {
    if (event.pointerType === "mouse" || editingRoomId) {
      return;
    }

    clearLongPressTimer();
    didLongPressRef.current = false;
    longPressTimerRef.current = window.setTimeout(() => {
      didLongPressRef.current = true;
      setActionMenuRoomId(room.sessionId);
      longPressTimerRef.current = null;
    }, 520);
  };

  const stopRoomLongPress = () => {
    clearLongPressTimer();
  };

  const handleSelectRoom = (sessionId: string) => {
    if (didLongPressRef.current) {
      didLongPressRef.current = false;
      return;
    }

    setActionMenuRoomId(null);
    onSelectRoom(sessionId);
  };

  const confirmDeleteRoom = () => {
    if (!deleteTargetRoom) {
      return;
    }

    onDeleteRoom(deleteTargetRoom.sessionId);
    setDeleteTargetRoom(null);
  };

  const deleteConfirmModal =
    deleteTargetRoom && typeof document !== "undefined"
      ? createPortal(
          <div className="fixed inset-0 z-100 flex items-center justify-center bg-um-txtblack/20 px-6 backdrop-blur-[2px]">
            <div className="w-full max-w-90 rounded-3xl border border-[#eadfce] bg-white p-5 shadow-[0_18px_50px_rgba(61,44,30,0.18)]">
              <p className="body2 text-um-txtblack">채팅방을 삭제할까요?</p>
              <p className="mt-2 footnote2 text-um-lilacAsh">
                삭제하면 목록에서 사라지며 되돌릴 수 없습니다
              </p>

              <div className="mt-5 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setDeleteTargetRoom(null)}
                  className="rounded-2xl px-4 py-2 body3 text-um-lilacAsh transition hover:bg-um-rice"
                >
                  취소
                </button>
                <button
                  type="button"
                  onClick={confirmDeleteRoom}
                  className="rounded-2xl bg-red-500 px-4 py-2 body3 text-white transition hover:bg-red-600"
                >
                  삭제
                </button>
              </div>
            </div>
          </div>,
          document.body
        )
      : null;

  return (
    <>
      <aside className="fixed inset-y-0 left-0 z-30 flex h-dvh w-[320px] flex-col overflow-hidden border-r border-[#e9dfd5] bg-white/94 backdrop-blur-xl">
        <div className="flex shrink-0 items-center justify-between px-7 pb-6 pt-4">
          <div className="grid place-items-center rounded-2xl text-um-chocoBrown">
            <img
              src={nurukchat}
              alt="AI 누룩 챗"
              className="h-12 cursor-pointer rounded-xl hover:bg-um-rice"
              onClick={() => navigate("/")}
            />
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
          <div className="flex h-full min-h-0 flex-col rounded-[28px]">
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
                    <span className="body2">새 채팅</span>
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

              <p className="title6 text-um-lilacAsh">채팅 목록</p>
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
                  <p className="px-5 py-3 body3 text-um-lilacAsh">아직 채팅 내역이 없어요.</p>
                )}

                {rooms.map((room) => {
                  const isActive = room.sessionId === activeSessionId;
                  const isEditing = room.sessionId === editingRoomId;
                  const isActionMenuOpen = room.sessionId === actionMenuRoomId;
                  const editingTitleNonSpaceLength = countNonSpaceCharacters(editingTitle);

                  return (
                    <div
                      key={room.sessionId}
                      className="group relative"
                      onMouseEnter={() => schedulePrefetchRoom(room.sessionId)}
                      onMouseLeave={clearPrefetchTimer}
                      onPointerDown={(event) => startRoomLongPress(room, event)}
                      onPointerUp={stopRoomLongPress}
                      onPointerCancel={stopRoomLongPress}
                      onPointerLeave={stopRoomLongPress}
                      onContextMenu={(event) => {
                        if (isActionMenuOpen) {
                          event.preventDefault();
                        }
                      }}
                    >
                      {isEditing ? (
                        <div>
                          <input
                            value={editingTitle}
                            autoFocus
                            onChange={(event) => {
                              setEditingTitle(limitChatRoomTitle(event.target.value));
                              setEditingTitleError(null);
                            }}
                            onBlur={finishEditingRoom}
                            onKeyDown={(event) => {
                              if (event.key === "Enter") {
                                event.currentTarget.blur();
                              }

                              if (event.key === "Escape") {
                                cancelEditingRoom();
                              }
                            }}
                            className={twMerge(
                              "w-full rounded-3xl border border-[#eadfce] bg-white px-5 py-2.5 body2 text-um-txtblack outline-none ring-2 ring-transparent transition focus:ring-[#f4e9dd]",
                              editingTitleError && "border-red-300 focus:ring-red-100"
                            )}
                            aria-label="채팅방 이름 수정"
                            aria-invalid={Boolean(editingTitleError)}
                          />
                          <div className="flex min-h-5 items-center justify-between px-5 pt-1">
                            <p className="footnote3 text-red-500">{editingTitleError ?? ""}</p>
                            <p className="footnote3 text-um-lilacAsh">
                              {editingTitleNonSpaceLength}/{CHAT_ROOM_TITLE_MAX_NON_SPACE_LENGTH}
                            </p>
                          </div>
                        </div>
                      ) : (
                        <>
                          <div
                            className={twMerge(
                              "flex w-full items-center gap-1 rounded-3xl px-5 py-2.5 body2 transition",
                              isActive
                                ? "bg-[#f4e9dd] text-um-txtblack"
                                : "text-um-txtblack hover:bg-um-rice"
                            )}
                          >
                            <button
                              type="button"
                              onFocus={() => onPrefetchRoom(room.sessionId)}
                              onClick={() => handleSelectRoom(room.sessionId)}
                              className="min-w-0 flex-1 text-left"
                            >
                              <span className="block truncate">
                                {room.title || "이름 없는 채팅"}
                              </span>
                            </button>

                            <div className="flex shrink-0 items-center gap-0.5 opacity-0 transition group-hover:opacity-100 focus-within:opacity-100">
                              <button
                                type="button"
                                onClick={() => startEditingRoom(room)}
                                className="grid size-7 place-items-center rounded-full text-um-lilacAsh transition hover:bg-white hover:text-um-chocoBrown"
                                aria-label="채팅방 이름 수정"
                              >
                                <Pencil className="size-3.5 stroke-[1.8]" />
                              </button>

                              <button
                                type="button"
                                onClick={() => openDeleteConfirm(room)}
                                className="grid size-7 place-items-center rounded-full text-um-lilacAsh transition hover:bg-white hover:text-red-500"
                                aria-label="채팅방 삭제"
                              >
                                <Trash2 className="size-3.5 stroke-[1.8]" />
                              </button>
                            </div>
                          </div>

                          {isActionMenuOpen ? (
                            <div className="mx-4 mb-2 mt-1 flex overflow-hidden rounded-2xl border border-[#eadfce] bg-white shadow-[0_10px_28px_rgba(61,44,30,0.12)]">
                              <button
                                type="button"
                                onClick={() => startEditingRoom(room)}
                                className="flex flex-1 items-center justify-center gap-1.5 px-3 py-2 footnote2 text-um-chocoBrown transition active:bg-um-rice"
                              >
                                <Pencil className="size-3.5 stroke-[1.8]" />
                                <span>이름 변경</span>
                              </button>
                              <button
                                type="button"
                                onClick={() => openDeleteConfirm(room)}
                                className="flex flex-1 items-center justify-center gap-1.5 border-l border-[#eadfce] px-3 py-2 footnote2 text-red-500 transition active:bg-red-50"
                              >
                                <Trash2 className="size-3.5 stroke-[1.8]" />
                                <span>삭제</span>
                              </button>
                            </div>
                          ) : null}
                        </>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>

        <div className="shrink-0 border-t border-[#e9dfd5] px-7 py-5">
          <div ref={profileCardRef} className="relative rounded-3xl">
            {isAuthenticated && isProfileOpen ? (
              <div className="absolute bottom-[calc(100%+10px)] left-0 right-0 rounded-3xl border border-[#e9dfd5] bg-white p-3 shadow-[0_18px_50px_rgba(61,44,30,0.16)]">
                <div className="mb-3 min-w-0 px-2">
                  <p className="body3 truncate text-um-txtblack">{user.nickname}</p>
                  <p className="footnote2 truncate text-um-lilacAsh">{user.email}</p>
                </div>

                <button
                  type="button"
                  onClick={handleNavigateMyPage}
                  className="flex w-full items-center gap-2 rounded-2xl px-3 py-2 body3 text-um-chocoBrown transition hover:bg-um-rice"
                >
                  <UserRound className="size-4 stroke-[1.8]" />
                  <span>마이페이지</span>
                </button>

                <button
                  type="button"
                  onClick={handleLogout}
                  disabled={logoutMutation.isPending}
                  className="mt-1 flex w-full items-center gap-2 rounded-2xl px-3 py-2 body3 text-um-chocoBrown transition hover:bg-um-rice disabled:cursor-default disabled:opacity-60"
                >
                  <LogOut className="size-4 stroke-[1.8]" />
                  <span>로그아웃</span>
                </button>
              </div>
            ) : null}

            <div
              className={twMerge(
                "flex items-center gap-3 transition",
                !isAuthenticated && "blur-[3px]"
              )}
            >
              <button
                type="button"
                onClick={() => setIsProfileOpen((isOpen) => !isOpen)}
                disabled={!isAuthenticated}
                aria-expanded={isProfileOpen}
                className="flex min-w-0 flex-1 rounded-3xl px-1 py-1 text-left transition hover:bg-um-rice disabled:cursor-default disabled:hover:bg-transparent"
              >
                <div className="min-w-0 flex-1">
                  <p className="body3 truncate text-um-txtblack">
                    {user?.nickname ?? "로그인이 필요해요"}
                  </p>
                  <p className="footnote2 truncate text-um-lilacAsh">
                    {user?.email ?? "로그인하면 AI 채팅을 사용할 수 있어요."}
                  </p>
                </div>
              </button>

              <button
                type="button"
                className="grid size-9 place-items-center rounded-full text-um-lilacAsh transition hover:bg-um-rice hover:text-um-chocoBrown disabled:cursor-default disabled:opacity-60"
                aria-label="프로필 메뉴 열기"
                onClick={() => setIsProfileOpen((isOpen) => !isOpen)}
                disabled={!isAuthenticated}
              >
                <Ellipsis className="size-5 stroke-[1.8]" />
              </button>
            </div>

            {!isAuthenticated ? (
              <div className="absolute inset-0 flex items-center justify-center rounded-3xl bg-white/70 px-4 text-center backdrop-blur-[2px]">
                <p className="body3 text-um-chocoBrown">로그인하면 AI 채팅을 이어갈 수 있어요.</p>
              </div>
            ) : null}
          </div>
        </div>
      </aside>
      {deleteConfirmModal}
    </>
  );
}

export default AiChatSidebar;

import { splitMarkdownChunks, wait } from "@/features/ai-chat/lib/streamMarkdown";
import {
  createEmptyRoom,
  createRoomId,
  createTimestamp,
  initialRooms,
} from "@/features/ai-chat/mock/chatMockData";
import { getMockMarkdownAnswer } from "@/features/ai-chat/mock/mockAnswer";
import type { ChatRoom } from "@/features/ai-chat/types";
import { create } from "zustand";

type ChatState = {
  rooms: ChatRoom[];
  activeRoomId: string;
  sidebarOpen: boolean;
  isReplying: boolean;
  setActiveRoom: (roomId: string) => void;
  setSidebarOpen: (isOpen: boolean) => void;
  toggleSidebar: () => void;
  createRoom: () => void;
  sendMessage: (input: string) => Promise<void>;
};

export const useAiChatStore = create<ChatState>((set, get) => ({
  rooms: initialRooms,
  activeRoomId: initialRooms[0].id,
  sidebarOpen: true,
  isReplying: false,
  setActiveRoom: (roomId) => set({ activeRoomId: roomId }),
  setSidebarOpen: (isOpen) => set({ sidebarOpen: isOpen }),
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  createRoom: () =>
    set((state) => {
      const room = createEmptyRoom();
      return {
        rooms: [room, ...state.rooms],
        activeRoomId: room.id,
      };
    }),
  sendMessage: async (input) => {
    const question = input.trim();

    if (!question || get().isReplying) {
      return;
    }

    const activeRoomId = get().activeRoomId;
    const userMessage = {
      id: createRoomId(),
      role: "user" as const,
      content: question,
      createdAt: createTimestamp(),
    };
    const assistantMessageId = createRoomId();
    const answer = getMockMarkdownAnswer(question);

    set((state) => ({
      isReplying: true,
      rooms: state.rooms.map((room) =>
        room.id === activeRoomId
          ? {
              ...room,
              title: room.title === "새 채팅" ? question.slice(0, 18) : room.title,
              preview: question,
              messages: [
                ...room.messages,
                userMessage,
                {
                  id: assistantMessageId,
                  role: "assistant" as const,
                  content: "",
                  createdAt: createTimestamp(),
                  isStreaming: true,
                },
              ],
            }
          : room,
      ),
    }));

    let built = "";

    for (const chunk of splitMarkdownChunks(answer)) {
      built += chunk;
      await wait(55);

      set((state) => ({
        rooms: state.rooms.map((room) =>
          room.id === activeRoomId
            ? {
                ...room,
                preview: answer.replace(/\s+/g, " ").slice(0, 46),
                messages: room.messages.map((message) =>
                  message.id === assistantMessageId
                    ? {
                        ...message,
                        content: built,
                        isStreaming: true,
                      }
                    : message,
                ),
              }
            : room,
        ),
      }));
    }

    set((state) => ({
      isReplying: false,
      rooms: state.rooms.map((room) =>
        room.id === activeRoomId
          ? {
              ...room,
              messages: room.messages.map((message) =>
                message.id === assistantMessageId
                  ? {
                      ...message,
                      content: answer,
                      isStreaming: false,
                    }
                  : message,
              ),
            }
          : room,
      ),
    }));
  },
}));

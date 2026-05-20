import { create } from "zustand";

import type { LiquorType } from "@/features/ai-chat/types";

type ChatState = {
  activeSessionId: string | null;
  liquorType: LiquorType;
  sidebarOpen: boolean;
  reset: () => void;
  setActiveSession: (sessionId: string | null) => void;
  setLiquorType: (liquorType: LiquorType) => void;
  setSidebarOpen: (isOpen: boolean) => void;
  toggleSidebar: () => void;
};

export const useAiChatStore = create<ChatState>((set) => ({
  activeSessionId: null,
  liquorType: "traditional",
  sidebarOpen: true,
  reset: () => set({ activeSessionId: null, sidebarOpen: true }),
  setActiveSession: (sessionId) => set({ activeSessionId: sessionId }),
  setLiquorType: (liquorType) => set({ liquorType }),
  setSidebarOpen: (isOpen) => set({ sidebarOpen: isOpen }),
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
}));

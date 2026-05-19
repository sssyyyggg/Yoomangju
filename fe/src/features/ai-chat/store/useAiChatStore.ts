import { create } from "zustand";

type ChatState = {
  activeSessionId: string | null;
  sidebarOpen: boolean;
  reset: () => void;
  setActiveSession: (sessionId: string | null) => void;
  setSidebarOpen: (isOpen: boolean) => void;
  toggleSidebar: () => void;
};

export const useAiChatStore = create<ChatState>((set) => ({
  activeSessionId: null,
  sidebarOpen: true,
  reset: () => set({ activeSessionId: null, sidebarOpen: true }),
  setActiveSession: (sessionId) => set({ activeSessionId: sessionId }),
  setSidebarOpen: (isOpen) => set({ sidebarOpen: isOpen }),
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
}));

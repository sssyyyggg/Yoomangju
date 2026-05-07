import { api } from "@/shared/lib/axios";

import type {
  AskChatRequest,
  AskChatResponse,
  ChatMessagesResponse,
  ChatMessageResponse,
  ChatRoomsResponse,
  ChatRoomResponse,
} from "./types";

export const aiChatApi = {
  ask: async (payload: AskChatRequest): Promise<ChatMessageResponse> => {
    const response = await api.post<AskChatResponse>("/api/chats/ask", payload);
    return response.data.data;
  },

  getRooms: async (): Promise<ChatRoomResponse[]> => {
    const response = await api.get<ChatRoomsResponse>("/api/chats");
    return response.data.data;
  },

  getMessages: async (
    sessionId: string,
    cursorId?: string | null
  ): Promise<ChatMessageResponse[]> => {
    if (!sessionId) {
      return [];
    }

    const response = await api.get<ChatMessagesResponse>(`/api/chats/${sessionId}/messages`, {
      params: cursorId ? { cursorId } : undefined,
    });

    return response.data.data;
  },
};

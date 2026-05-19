import { api } from "@/shared/lib/axios";

import type {
  AskChatRequest,
  AskChatResponse,
  ChatMessagesResponse,
  ChatMessageResponse,
  ChatRoomsResponse,
  ChatRoomResponse,
  DeleteChatRoomResponse,
  UpdateChatRoomTitleRequest,
  UpdateChatRoomTitleResponse,
} from "./types";
import { isValidChatSessionId } from "./utils/chatSession";

function normalizeMessage(
  message: ChatMessageResponse,
  fallbackSessionId: string | null
): ChatMessageResponse {
  return {
    ...message,
    sessionId: isValidChatSessionId(message.sessionId) ? message.sessionId : fallbackSessionId,
    relatedRecipeIds: message.relatedRecipeIds ?? [],
    recipeIds: message.recipeIds ?? [],
    recipeInfos: message.recipeInfos ?? [],
  };
}

export const aiChatApi = {
  ask: async (payload: AskChatRequest): Promise<ChatMessageResponse> => {
    const response = await api.post<AskChatResponse>("/api/chats/ask", payload, {
      timeout: 120000,
    });
    return normalizeMessage(response.data.data, payload.sessionId ?? null);
  },

  getRooms: async (): Promise<ChatRoomResponse[]> => {
    const response = await api.get<ChatRoomsResponse>("/api/chats");
    return response.data.data.filter((room) => isValidChatSessionId(room.sessionId));
  },

  getMessages: async (
    sessionId: string,
    cursorId?: string | null
  ): Promise<ChatMessageResponse[]> => {
    if (!isValidChatSessionId(sessionId)) {
      return [];
    }

    const response = await api.get<ChatMessagesResponse>(`/api/chats/${sessionId}/messages`, {
      params: cursorId ? { cursorId } : undefined,
    });

    return response.data.data.map((message) => normalizeMessage(message, sessionId));
  },

  updateRoomTitle: async (
    sessionId: string,
    payload: UpdateChatRoomTitleRequest
  ): Promise<ChatRoomResponse> => {
    const response = await api.patch<UpdateChatRoomTitleResponse>(
      `/api/chats/${sessionId}/title`,
      payload
    );

    return response.data.data;
  },

  deleteRoom: async (sessionId: string): Promise<void> => {
    await api.delete<DeleteChatRoomResponse>(`/api/chats/${sessionId}`);
  },
};

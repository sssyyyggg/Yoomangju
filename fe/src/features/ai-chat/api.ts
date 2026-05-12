import { api } from "@/shared/lib/axios";

import type {
  AskChatRequest,
  AskChatResponse,
  ChatMessagesResponse,
  ChatMessageResponse,
  ChatRoomsResponse,
  ChatRoomResponse,
} from "./types";
import { debugAiChat } from "./utils/chatDebug";
import { isValidChatSessionId } from "./utils/chatSession";

function normalizeMessage(
  message: ChatMessageResponse,
  fallbackSessionId: string | null
): ChatMessageResponse {
  return {
    ...message,
    sessionId: isValidChatSessionId(message.sessionId) ? message.sessionId : fallbackSessionId,
    relatedRecipeIds: message.relatedRecipeIds ?? [],
  };
}

export const aiChatApi = {
  ask: async (payload: AskChatRequest, signal?: AbortSignal): Promise<ChatMessageResponse> => {
    const response = await api.post<AskChatResponse>("/api/chats/ask", payload, {
      signal,
      timeout: 30000,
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

    debugAiChat("GET messages request", {
      sessionId,
      cursorId: cursorId ?? null,
      url: cursorId
        ? `/api/chats/${sessionId}/messages?cursorId=${cursorId}`
        : `/api/chats/${sessionId}/messages`,
    });

    const response = await api.get<ChatMessagesResponse>(`/api/chats/${sessionId}/messages`, {
      params: cursorId ? { cursorId } : undefined,
    });

    const messages = response.data.data.map((message) => normalizeMessage(message, sessionId));

    debugAiChat("GET messages response", {
      sessionId,
      cursorId: cursorId ?? null,
      count: messages.length,
      oldestMessageId: messages.at(-1)?.messageId ?? null,
      newestMessageId: messages[0]?.messageId ?? null,
    });

    return messages;
  },
};

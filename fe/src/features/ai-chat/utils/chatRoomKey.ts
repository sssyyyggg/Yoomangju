import { NEW_CHAT_QUERY_KEY } from "@/features/ai-chat/constants/chat";

export function getChatRoomKey(sessionId: string | null) {
  return sessionId ?? NEW_CHAT_QUERY_KEY;
}

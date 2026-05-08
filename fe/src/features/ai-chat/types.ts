import type { ApiResponse } from "@/shared/types/commonApiType";

export type ChatRole = "user" | "assistant";
export type ChatMessageStatus = "sending" | "pending" | "sent" | "error" | "canceled";

export type AskChatRequest = {
  sessionId?: string | null;
  question: string;
};

export type ChatMessageResponse = {
  sessionId: string | null;
  messageId: string;
  role: string;
  content: string;
  timestamp: string;
  relatedRecipeIds: string[] | null;
};

export type ChatRoomResponse = {
  sessionId: string;
  title: string;
  lastMessagePreview: string;
  updatedAt: string;
};

export type ChatMessage = {
  sessionId: string | null;
  messageId: string;
  role: ChatRole;
  content: string;
  timestamp: string;
  relatedRecipeIds: string[];
  isPending?: boolean;
  status?: ChatMessageStatus;
};

export type ChatRoom = {
  sessionId: string;
  title: string;
  lastMessagePreview: string;
  updatedAt: string;
};

export type AskChatResponse = ApiResponse<ChatMessageResponse>;
export type ChatRoomsResponse = ApiResponse<ChatRoomResponse[]>;
export type ChatMessagesResponse = ApiResponse<ChatMessageResponse[]>;

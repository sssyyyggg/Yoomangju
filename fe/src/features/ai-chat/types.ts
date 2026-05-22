import type { ApiResponse } from "@/shared/types/commonApiType";

export type ChatRole = "user" | "assistant";
export type ChatMessageStatus = "sending" | "pending" | "sent" | "error";
export type LiquorType = "traditional" | "modern";

export type AskChatRequest = {
  sessionId?: string | null;
  question: string;
  liquorType: LiquorType;
};

export type ChatMessageResponse = {
  sessionId: string | null;
  messageId: string;
  role: string;
  content: string;
  timestamp: string;
  relatedRecipeIds: string[];
  recipeIds: number[];
  recipeInfos: ChatRecipeInfo[];
};

export type ChatRecipeInfo = {
  recipeId: number;
  title: string;
  source: string;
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
  recipeIds: number[];
  recipeInfos: ChatRecipeInfo[];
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
export type UpdateChatRoomTitleRequest = {
  title: string;
};
export type UpdateChatRoomTitleResponse = ApiResponse<ChatRoomResponse>;
export type DeleteChatRoomResponse = ApiResponse<Record<string, never>>;

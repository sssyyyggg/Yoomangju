export type ChatRole = "user" | "assistant";

export type ChatMessage = {
  id: string;
  role: ChatRole;
  content: string;
  createdAt: string;
  isStreaming?: boolean;
};

export type ChatRoom = {
  id: string;
  title: string;
  preview: string;
  messages: ChatMessage[];
};

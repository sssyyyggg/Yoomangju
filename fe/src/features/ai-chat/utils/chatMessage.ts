import { SELECTION_OPTION_TRIGGER_TEXT } from "@/features/ai-chat/constants/chat";
import type { ChatMessage, ChatMessageResponse } from "@/features/ai-chat/types";

export type NumberedOption = {
  label: string;
  value: string;
};

export function createPendingUserMessage(
  question: string,
  sessionId: string | null
): ChatMessage {
  return {
    sessionId,
    messageId: `local-user-${Date.now()}`,
    role: "user",
    content: question,
    timestamp: new Date().toISOString(),
    relatedRecipeIds: [],
    status: "sending",
  };
}

export function createPendingAssistantMessage(sessionId: string | null): ChatMessage {
  return {
    sessionId,
    messageId: `local-assistant-${Date.now()}`,
    role: "assistant",
    content: "",
    timestamp: new Date().toISOString(),
    relatedRecipeIds: [],
    isPending: true,
    status: "pending",
  };
}

export function createErrorAssistantMessage(
  sessionId: string | null,
  content = "답변을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요."
): ChatMessage {
  return {
    sessionId,
    messageId: `local-assistant-error-${Date.now()}`,
    role: "assistant",
    content,
    timestamp: new Date().toISOString(),
    relatedRecipeIds: [],
    status: "error",
  };
}

export function createCanceledAssistantMessage(sessionId: string | null): ChatMessage {
  return {
    sessionId,
    messageId: `local-assistant-canceled-${Date.now()}`,
    role: "assistant",
    content: "답변 생성을 중단했습니다.",
    timestamp: new Date().toISOString(),
    relatedRecipeIds: [],
    status: "canceled",
  };
}

export function formatChatMessageTime(timestamp: string) {
  return new Intl.DateTimeFormat("ko-KR", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(timestamp));
}

export function parseNumberedSelection(content: string): {
  intro: string;
  options: NumberedOption[];
} | null {
  const lines = content.split("\n");
  const introLines: string[] = [];
  const options: NumberedOption[] = [];
  let foundOption = false;

  for (const line of lines) {
    const match = line.match(/^(\d+)\.\s+(.+)$/);

    if (match) {
      foundOption = true;
      options.push({
        label: `${match[1]}. ${match[2]}`,
        value: match[1],
      });
      continue;
    }

    if (!foundOption) {
      introLines.push(line);
    }
  }

  if (options.length < 2 || !content.includes(SELECTION_OPTION_TRIGGER_TEXT)) {
    return null;
  }

  return {
    intro: introLines.join("\n").trim(),
    options,
  };
}

export function normalizeChatRole(role: string): ChatMessage["role"] {
  return role === "user" ? "user" : "assistant";
}

export function toChatMessage(
  message: ChatMessageResponse,
  fallbackSessionId: string | null = null
): ChatMessage {
  return {
    sessionId: message.sessionId ?? fallbackSessionId,
    messageId: message.messageId,
    role: normalizeChatRole(message.role),
    content: message.content,
    timestamp: message.timestamp,
    relatedRecipeIds: message.relatedRecipeIds ?? [],
    status: "sent",
  };
}

function isServerConfirmedMessage(fetchedMessages: ChatMessage[], localMessage: ChatMessage) {
  if (!localMessage.messageId.startsWith("local-")) {
    return fetchedMessages.some((message) => message.messageId === localMessage.messageId);
  }

  return fetchedMessages.some(
    (message) =>
      message.role === localMessage.role &&
      message.content === localMessage.content &&
      (!localMessage.sessionId || message.sessionId === localMessage.sessionId)
  );
}

export function mergeMessagePages(
  pages: ChatMessageResponse[][],
  sessionId: string | null
): ChatMessage[] {
  const messagesById = new Map<string, ChatMessage>();

  pages
    .flat()
    .map((message) => toChatMessage(message, sessionId))
    .forEach((message) => {
      messagesById.set(message.messageId, message);
    });

  return [...messagesById.values()].sort(
    (a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
  );
}

export function getOldestMessageId(messages: ChatMessageResponse[]) {
  if (messages.length === 0) {
    return undefined;
  }

  return messages.reduce((oldest, message) =>
    new Date(message.timestamp).getTime() < new Date(oldest.timestamp).getTime()
      ? message
      : oldest
  ).messageId;
}

export function getOldestMessageIdFromPages(pages: ChatMessageResponse[][]) {
  return getOldestMessageId(pages.flat());
}

export function mergeFetchedAndPendingMessages(
  fetchedMessages: ChatMessage[],
  pendingMessages: ChatMessage[],
  activeSessionId: string | null
) {
  const visiblePendingMessages = pendingMessages.filter(
    (message) => !isServerConfirmedMessage(fetchedMessages, message)
  );

  if (visiblePendingMessages.length === 0) {
    return fetchedMessages;
  }

  if (visiblePendingMessages.every((message) => message.sessionId === activeSessionId)) {
    return [...fetchedMessages, ...visiblePendingMessages];
  }

  if (!activeSessionId && visiblePendingMessages.every((message) => !message.sessionId)) {
    return visiblePendingMessages;
  }

  return fetchedMessages;
}

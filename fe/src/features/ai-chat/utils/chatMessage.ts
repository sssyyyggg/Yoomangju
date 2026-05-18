import { SELECTION_OPTION_TRIGGER_TEXT } from "@/features/ai-chat/constants/chat";
import type { ChatMessage, ChatMessageResponse } from "@/features/ai-chat/types";

export type NumberedOption = {
  label: string;
  value: string;
};

export type RecipeReferenceBlock =
  | {
      type: "text";
      content: string;
    }
  | {
      type: "recipeLink";
      label: string;
      href: string;
      suffix: string;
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
    recipeIds: [],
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
    recipeIds: [],
    isPending: true,
    status: "pending",
  };
}

export function createErrorAssistantMessage(
  sessionId: string | null,
  content = "답변을 가져오지 못했어요. 잠시 후 다시 시도해주세요."
): ChatMessage {
  return {
    sessionId,
    messageId: `local-assistant-error-${Date.now()}`,
    role: "assistant",
    content,
    timestamp: new Date().toISOString(),
    relatedRecipeIds: [],
    recipeIds: [],
    status: "error",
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

export function getVisibleAssistantContent(content: string) {
  const metadataDelimiterMatch = content.match(/(^|\n)---+\s*(\n|$)/);

  if (!metadataDelimiterMatch || metadataDelimiterMatch.index === undefined) {
    return content;
  }

  return content.slice(0, metadataDelimiterMatch.index).trimEnd();
}

export function parseNumberedSelection(
  content: string,
  relatedRecipeIds?: string[]
): {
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

  const hasSelectionTrigger = content.includes(SELECTION_OPTION_TRIGGER_TEXT);
  const hasRelatedRecipes = Boolean(relatedRecipeIds?.length);

  if (options.length < 2 || !hasSelectionTrigger || hasRelatedRecipes) {
    return null;
  }

  return {
    intro: introLines.join("\n").trim(),
    options,
  };
}

export function parseRecipeReferenceBlocks(
  content: string,
  relatedRecipeIds: string[],
  recipeIds: number[] = []
): RecipeReferenceBlock[] | null {
  if (relatedRecipeIds.length === 0 && recipeIds.length === 0) {
    return null;
  }

  const blocks: RecipeReferenceBlock[] = [];
  const textBuffer: string[] = [];
  const flushText = () => {
    const text = textBuffer.join("\n").trim();

    if (text) {
      blocks.push({
        type: "text",
        content: text,
      });
    }

    textBuffer.length = 0;
  };

  content.split("\n").forEach((line) => {
    const match = line.match(/^(\d+)\.\s+\*\*(.+?)\*\*(.*)$/);
    const optionIndex = match ? Number(match[1]) - 1 : -1;
    const recipeId = recipeIds[optionIndex] ?? relatedRecipeIds[optionIndex];

    if (match && recipeId) {
      flushText();
      blocks.push({
        type: "recipeLink",
        label: `${match[1]}. ${match[2]}`,
        href: `/recipes/${recipeId}`,
        suffix: match[3].trim(),
      });
      return;
    }

    textBuffer.push(line);
  });

  flushText();

  return blocks.some((block) => block.type === "recipeLink") ? blocks : null;
}

function isRecipeDetailContent(content: string) {
  const hasRecipeDetailClassification = content.includes("질문 분류: RECIPE_DETAIL");
  const hasRecipeDetailSections =
    content.includes("제조법:") && content.includes("재료:") && content.includes("과정:");
  const hasLiteratureRecipeHeading = /^#{1,6}\s+\[[^\]]+\]\s+.+/m.test(content);

  return hasRecipeDetailClassification || hasRecipeDetailSections || hasLiteratureRecipeHeading;
}

export function canCopyAssistantMessage(message: ChatMessage) {
  const visibleContent = getVisibleAssistantContent(message.content);

  if (message.role !== "assistant" || message.status !== "sent" || !visibleContent.trim()) {
    return false;
  }

  return (
    Boolean(
      parseRecipeReferenceBlocks(visibleContent, message.relatedRecipeIds, message.recipeIds)
    ) ||
    isRecipeDetailContent(visibleContent)
  );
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
    recipeIds: message.recipeIds ?? [],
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

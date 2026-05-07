import {
  type InfiniteData,
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { QUERY_KEYS } from "@/shared/constants/queryKeys";

import { aiChatApi } from "../api";
import type { AskChatRequest, ChatMessage, ChatMessageResponse, ChatRoom } from "../types";

const CHAT_MESSAGE_PAGE_SIZE = 20;

function normalizeRole(role: string): ChatMessage["role"] {
  return role === "user" ? "user" : "assistant";
}

export function toChatRoom(room: ChatRoom): ChatRoom {
  return room;
}

export function toChatMessage(
  message: ChatMessageResponse,
  fallbackSessionId: string | null = null
): ChatMessage {
  return {
    sessionId: message.sessionId ?? fallbackSessionId,
    messageId: message.messageId,
    role: normalizeRole(message.role),
    content: message.content,
    timestamp: message.timestamp,
    relatedRecipeIds: message.relatedRecipeIds ?? [],
  };
}

function getOldestMessageId(messages: ChatMessageResponse[]) {
  if (messages.length === 0) {
    return undefined;
  }

  return messages.reduce((oldest, message) =>
    new Date(message.timestamp).getTime() < new Date(oldest.timestamp).getTime() ? message : oldest
  ).messageId;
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

export function useChatRooms() {
  return useQuery({
    queryKey: QUERY_KEYS.chatbot.ROOMS(),
    queryFn: aiChatApi.getRooms,
    select: (rooms) => rooms.map(toChatRoom),
  });
}

export function useChatMessages(sessionId: string | null) {
  return useInfiniteQuery({
    queryKey: QUERY_KEYS.chatbot.MESSAGES(sessionId ?? "new"),
    queryFn: ({ pageParam }) => {
      if (!sessionId) {
        return Promise.resolve([]);
      }

      return aiChatApi.getMessages(sessionId, pageParam);
    },
    enabled: !!sessionId,
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => {
      if (lastPage.length < CHAT_MESSAGE_PAGE_SIZE) {
        return undefined;
      }

      return getOldestMessageId(lastPage);
    },
    select: (data) => ({
      ...data,
      pages: data.pages,
      flatMessages: mergeMessagePages(data.pages, sessionId),
    }),
  });
}

export function useAskChat() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: AskChatRequest) => aiChatApi.ask(payload),
    onSuccess: async (answer, variables) => {
      await queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.chatbot.ROOMS(),
      });

      const sessionId = answer.sessionId || variables.sessionId;

      if (sessionId) {
        queryClient.setQueryData<InfiniteData<ChatMessageResponse[]>>(
          QUERY_KEYS.chatbot.MESSAGES(sessionId),
          (current) => {
            if (!current) {
              return current;
            }

            const exists = current.pages.some((page) =>
              page.some((message) => message.messageId === answer.messageId)
            );

            if (exists) {
              return current;
            }

            return {
              ...current,
              pages: current.pages.map((page, index) => (index === 0 ? [...page, answer] : page)),
            };
          }
        );

        await queryClient.invalidateQueries({
          queryKey: QUERY_KEYS.chatbot.MESSAGES(sessionId),
        });
      }
    },
  });
}

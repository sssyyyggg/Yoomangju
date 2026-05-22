import { useInfiniteQuery } from "@tanstack/react-query";

import { CHAT_MESSAGE_PAGE_SIZE, NEW_CHAT_QUERY_KEY } from "@/features/ai-chat/constants/chat";
import {
  getOldestMessageIdFromPages,
  mergeMessagePages,
} from "@/features/ai-chat/utils/chatMessage";
import { isValidChatSessionId } from "@/features/ai-chat/utils/chatSession";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";

import { aiChatApi } from "../api";

export function useChatMessages(sessionId: string | null) {
  const hasSessionId = isValidChatSessionId(sessionId);

  return useInfiniteQuery({
    queryKey: QUERY_KEYS.chatbot.MESSAGES(hasSessionId ? sessionId : NEW_CHAT_QUERY_KEY),
    queryFn: ({ pageParam }) => {
      if (!hasSessionId) {
        return Promise.resolve([]);
      }

      return aiChatApi.getMessages(sessionId, pageParam);
    },
    enabled: hasSessionId,
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage, allPages) => {
      if (lastPage.length === 0 || lastPage.length < CHAT_MESSAGE_PAGE_SIZE) {
        return undefined;
      }

      return getOldestMessageIdFromPages(allPages);
    },
    select: (data) => ({
      ...data,
      pages: data.pages,
      flatMessages: mergeMessagePages(data.pages, hasSessionId ? sessionId : null),
    }),
  });
}

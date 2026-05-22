import { useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";

import { aiChatApi } from "@/features/ai-chat/api";
import { CHAT_MESSAGE_PAGE_SIZE } from "@/features/ai-chat/constants/chat";
import type { ChatMessageResponse } from "@/features/ai-chat/types";
import { getOldestMessageIdFromPages } from "@/features/ai-chat/utils/chatMessage";
import { isValidChatSessionId } from "@/features/ai-chat/utils/chatSession";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";

export function usePrefetchChatMessages() {
  const queryClient = useQueryClient();

  return useCallback(
    (sessionId: string) => {
      if (!isValidChatSessionId(sessionId)) {
        return Promise.resolve();
      }

      return queryClient.prefetchInfiniteQuery({
        queryKey: QUERY_KEYS.chatbot.MESSAGES(sessionId),
        queryFn: ({ pageParam }) => aiChatApi.getMessages(sessionId, pageParam),
        initialPageParam: undefined as string | undefined,
        getNextPageParam: (
          lastPage: ChatMessageResponse[],
          allPages: ChatMessageResponse[][]
        ) => {
          if (lastPage.length === 0 || lastPage.length < CHAT_MESSAGE_PAGE_SIZE) {
            return undefined;
          }

          return getOldestMessageIdFromPages(allPages);
        },
        staleTime: 30_000,
        gcTime: 120_000,
      });
    },
    [queryClient]
  );
}

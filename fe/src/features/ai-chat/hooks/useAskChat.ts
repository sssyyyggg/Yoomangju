import { type InfiniteData, useMutation, useQueryClient } from "@tanstack/react-query";

import { QUERY_KEYS } from "@/shared/constants/queryKeys";

import { aiChatApi } from "../api";
import type { AskChatRequest, ChatMessageResponse, ChatRoom } from "../types";
import { updateExistingRoomCache } from "../utils/chatRoom";
import { isValidChatSessionId } from "../utils/chatSession";

type AskChatMutationVariables = AskChatRequest & {
  signal?: AbortSignal;
};

export function useAskChat() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ signal, ...payload }: AskChatMutationVariables) => aiChatApi.ask(payload, signal),
    onSuccess: async (answer, variables) => {
      const sessionId = isValidChatSessionId(answer.sessionId)
        ? answer.sessionId
        : variables.sessionId;

      if (isValidChatSessionId(sessionId)) {
        if (isValidChatSessionId(variables.sessionId)) {
          queryClient.setQueryData<ChatRoom[]>(
            QUERY_KEYS.chatbot.ROOMS(),
            (rooms) => updateExistingRoomCache(rooms, sessionId, answer)
          );
        } else {
          await queryClient.invalidateQueries({
            queryKey: QUERY_KEYS.chatbot.ROOMS(),
          });
        }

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
              pages: current.pages.map((page, index) =>
                index === 0 ? [...page, answer] : page
              ),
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

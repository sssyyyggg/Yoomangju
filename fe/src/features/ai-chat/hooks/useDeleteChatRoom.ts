import { useMutation, useQueryClient } from "@tanstack/react-query";

import { aiChatApi } from "@/features/ai-chat/api";
import type { ChatRoom } from "@/features/ai-chat/types";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";

export function useDeleteChatRoom() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (sessionId: string) => aiChatApi.deleteRoom(sessionId),
    onSuccess: (_data, sessionId) => {
      queryClient.setQueryData<ChatRoom[]>(QUERY_KEYS.chatbot.ROOMS(), (rooms) => {
        if (!rooms) {
          return rooms;
        }

        return rooms.filter((room) => room.sessionId !== sessionId);
      });

      queryClient.removeQueries({
        queryKey: QUERY_KEYS.chatbot.MESSAGES(sessionId),
      });
    },
  });
}

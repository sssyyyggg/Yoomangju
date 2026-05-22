import { useMutation, useQueryClient } from "@tanstack/react-query";

import { aiChatApi } from "@/features/ai-chat/api";
import type { ChatRoom } from "@/features/ai-chat/types";
import { sortRoomsByLatestUpdatedAt } from "@/features/ai-chat/utils/chatRoom";
import { QUERY_KEYS } from "@/shared/constants/queryKeys";

type UpdateChatRoomTitleVariables = {
  sessionId: string;
  title: string;
};

export function useUpdateChatRoomTitle() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ sessionId, title }: UpdateChatRoomTitleVariables) =>
      aiChatApi.updateRoomTitle(sessionId, { title }),
    onSuccess: (updatedRoom) => {
      queryClient.setQueryData<ChatRoom[]>(QUERY_KEYS.chatbot.ROOMS(), (rooms) => {
        if (!rooms) {
          return rooms;
        }

        return sortRoomsByLatestUpdatedAt(
          rooms.map((room) =>
            room.sessionId === updatedRoom.sessionId ? { ...room, ...updatedRoom } : room
          )
        );
      });
    },
  });
}

import { useQuery } from "@tanstack/react-query";

import { QUERY_KEYS } from "@/shared/constants/queryKeys";

import { aiChatApi } from "../api";
import type { ChatRoom } from "../types";
import { sortRoomsByLatestUpdatedAt } from "../utils/chatRoom";

export function toChatRoom(room: ChatRoom): ChatRoom {
  return room;
}

export function useChatRooms() {
  return useQuery({
    queryKey: QUERY_KEYS.chatbot.ROOMS(),
    queryFn: aiChatApi.getRooms,
    select: (rooms) => sortRoomsByLatestUpdatedAt(rooms.map(toChatRoom)),
  });
}

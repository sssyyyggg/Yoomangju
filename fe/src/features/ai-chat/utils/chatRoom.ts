import type { ChatMessageResponse, ChatRoom } from "@/features/ai-chat/types";

export function sortRoomsByLatestUpdatedAt(rooms: ChatRoom[]): ChatRoom[] {
  return [...rooms].sort(
    (a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
  );
}

export function updateExistingRoomCache(
  rooms: ChatRoom[] | undefined,
  sessionId: string,
  answer: ChatMessageResponse
): ChatRoom[] | undefined {
  if (!rooms) {
    return rooms;
  }

  const hasRoom = rooms.some((room) => room.sessionId === sessionId);

  if (!hasRoom) {
    return rooms;
  }

  return sortRoomsByLatestUpdatedAt(
    rooms.map((room) =>
      room.sessionId === sessionId
        ? {
            ...room,
            lastMessagePreview: answer.content,
            updatedAt: answer.timestamp,
          }
        : room
    )
  );
}

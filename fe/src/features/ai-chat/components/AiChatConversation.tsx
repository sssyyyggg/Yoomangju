import AiChatEmptyState from "@/features/ai-chat/components/AiChatEmptyState";
import AiChatMessage from "@/features/ai-chat/components/AiChatMessage";
import type { ChatRoom } from "@/features/ai-chat/types";

type AiChatConversationProps = {
  room: ChatRoom;
};

function AiChatConversation({ room }: AiChatConversationProps) {
  const shouldShowEmptyState = room.title === "새 채팅" && room.messages.length === 1;

  if (shouldShowEmptyState) {
    return <AiChatEmptyState />;
  }

  return (
    <div className="mx-auto flex w-full max-w-[920px] flex-col gap-12 px-2 pb-48 pt-6">
      {room.messages.map((message) => (
        <AiChatMessage key={message.id} message={message} />
      ))}
    </div>
  );
}

export default AiChatConversation;

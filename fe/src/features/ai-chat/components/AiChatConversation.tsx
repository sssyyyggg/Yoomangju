import AiChatEmptyState from "@/features/ai-chat/components/AiChatEmptyState";
import AiChatMessage from "@/features/ai-chat/components/AiChatMessage";
import { useChatScroll } from "@/features/ai-chat/hooks/useChatScroll";
import type { ChatMessage } from "@/features/ai-chat/types";
import type { ReactNode, RefObject } from "react";

type AiChatConversationProps = {
  messages: ChatMessage[];
  isLoading: boolean;
  isNewChat: boolean;
  activeSessionId: string | null;
  hasMore: boolean;
  isFetchingMore: boolean;
  scrollContainerRef: RefObject<HTMLDivElement | null>;
  onLoadMore: () => Promise<unknown> | void;
  onSelectOption: (value: string) => void;
  emptyComposer?: ReactNode;
};

function AiChatConversation({
  messages,
  isLoading,
  isNewChat,
  activeSessionId,
  hasMore,
  isFetchingMore,
  scrollContainerRef,
  onLoadMore,
  onSelectOption,
  emptyComposer,
}: AiChatConversationProps) {
  const { bottomRef, loadMoreRef } = useChatScroll({
    activeSessionId,
    hasMore,
    isFetchingMore,
    isLoading,
    messages,
    onLoadMore,
    scrollContainerRef,
  });
  const shouldShowEmptyState = isNewChat && messages.length === 0;

  if (shouldShowEmptyState) {
    return <AiChatEmptyState composer={emptyComposer} />;
  }

  if (isLoading) {
    return (
      <div className="mx-auto flex w-full max-w-230 flex-col gap-4 px-2 pb-20 pt-10">
        <div className="h-24 animate-pulse rounded-[34px] bg-white shadow-sm ring-1 ring-[#eee3d7]" />
        <div className="ml-auto h-16 w-2/3 animate-pulse rounded-[28px] bg-[#f4e9dd]" />
      </div>
    );
  }

  return (
    <div className="mx-auto flex w-full max-w-230 flex-col gap-12 px-2 pb-20 pt-6">
      <div ref={loadMoreRef} className="h-1" />

      {isFetchingMore && (
        <p className="text-center footnote2 text-um-lilacAsh">이전 대화를 불러오는 중입니다.</p>
      )}

      {messages.map((message) => (
        <AiChatMessage key={message.messageId} message={message} onSelectOption={onSelectOption} />
      ))}

      <div ref={bottomRef} className="h-1" />
    </div>
  );
}

export default AiChatConversation;

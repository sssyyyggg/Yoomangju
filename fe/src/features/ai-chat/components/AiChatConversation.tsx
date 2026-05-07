import AiChatEmptyState from "@/features/ai-chat/components/AiChatEmptyState";
import AiChatMessage from "@/features/ai-chat/components/AiChatMessage";
import type { ChatMessage } from "@/features/ai-chat/types";
import { useEffect, useRef, type ReactNode } from "react";

type AiChatConversationProps = {
  messages: ChatMessage[];
  isLoading: boolean;
  isNewChat: boolean;
  hasMore: boolean;
  isFetchingMore: boolean;
  onLoadMore: () => void;
  emptyComposer?: ReactNode;
};

function AiChatConversation({
  messages,
  isLoading,
  isNewChat,
  hasMore,
  isFetchingMore,
  onLoadMore,
  emptyComposer,
}: AiChatConversationProps) {
  const loadMoreRef = useRef<HTMLDivElement | null>(null);
  const shouldShowEmptyState = isNewChat && messages.length === 0;

  useEffect(() => {
    const target = loadMoreRef.current;

    if (!target || !hasMore || isFetchingMore) {
      return;
    }

    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        onLoadMore();
      }
    });

    observer.observe(target);

    return () => {
      observer.disconnect();
    };
  }, [hasMore, isFetchingMore, onLoadMore]);

  if (shouldShowEmptyState) {
    return <AiChatEmptyState composer={emptyComposer} />;
  }

  if (isLoading) {
    return (
      <div className="mx-auto flex w-full max-w-[920px] flex-col gap-4 px-2 pb-48 pt-10">
        <div className="h-24 animate-pulse rounded-[34px] bg-white shadow-sm ring-1 ring-[#eee3d7]" />
        <div className="ml-auto h-16 w-2/3 animate-pulse rounded-[28px] bg-[#f4e9dd]" />
      </div>
    );
  }

  return (
    <div className="mx-auto flex w-full max-w-[920px] flex-col gap-12 px-2 pb-48 pt-6">
      <div ref={loadMoreRef} className="h-1" />

      {isFetchingMore && (
        <p className="text-center footnote2 text-um-lilacAsh">
          이전 대화를 불러오는 중입니다.
        </p>
      )}

      {messages.map((message) => (
        <AiChatMessage key={message.messageId} message={message} />
      ))}
    </div>
  );
}

export default AiChatConversation;

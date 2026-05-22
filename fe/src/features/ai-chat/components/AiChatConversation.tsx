import AiChatEmptyState from "@/features/ai-chat/components/AiChatEmptyState";
import AiChatMessage from "@/features/ai-chat/components/AiChatMessage";
import { useChatScroll } from "@/features/ai-chat/hooks/useChatScroll";
import type { ChatMessage } from "@/features/ai-chat/types";
import type { RefObject } from "react";

type AiChatConversationProps = {
  messages: ChatMessage[];
  isLoading: boolean;
  isNewChat: boolean;
  activeSessionId: string | null;
  hasMore: boolean;
  isFetchingMore: boolean;
  scrollContainerRef: RefObject<HTMLDivElement | null>;
  onLoadMore: () => Promise<unknown> | void;
  selectedOptionByMessageId: Record<string, string>;
  onSelectOption: (messageId: string, value: string) => void;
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
  selectedOptionByMessageId,
  onSelectOption,
}: AiChatConversationProps) {
  const { bottomRef, loadMoreRef, setMessageElement } = useChatScroll({
    activeSessionId,
    hasMore,
    isFetchingMore,
    isLoading,
    messages,
    onLoadMore,
    scrollContainerRef,
  });
  const shouldShowEmptyState = isNewChat && messages.length === 0;

  if (isLoading) {
    return (
      <div className="mx-auto flex w-full max-w-230 flex-col gap-8 px-2 pb-24 pt-2 max-sm:pb-40">
        <div className="flex gap-4">
          <div className="size-12 shrink-0 animate-pulse rounded-full bg-white/70 shadow-sm ring-1 ring-[#eee3d7] backdrop-blur-md" />
          <div className="min-w-0 flex-1 space-y-3">
            <div className="h-4 w-28 animate-pulse rounded-full bg-[#eee3d7]/80 backdrop-blur-md" />
            <div className="space-y-2 rounded-[34px] rounded-tl-md bg-white/70 px-6 py-5 shadow-sm ring-1 ring-[#eee3d7] backdrop-blur-md">
              <div className="h-4 w-11/12 animate-pulse rounded-full bg-[#eee3d7]/90" />
              <div className="h-4 w-8/12 animate-pulse rounded-full bg-[#eee3d7]/80" />
              <div className="h-4 w-6/12 animate-pulse rounded-full bg-[#eee3d7]/70" />
            </div>
          </div>
        </div>

        <div className="ml-auto w-2/3 space-y-2 rounded-[28px] rounded-tr-md bg-[#f4e9dd]/80 px-6 py-4 shadow-sm backdrop-blur-md">
          <div className="ml-auto h-4 w-11/12 animate-pulse rounded-full bg-[#dbc8b7]/70" />
          <div className="ml-auto h-4 w-7/12 animate-pulse rounded-full bg-[#dbc8b7]/60" />
        </div>

        <div className="flex gap-4 opacity-75">
          <div className="size-12 shrink-0 animate-pulse rounded-full bg-white/60 shadow-sm ring-1 ring-[#eee3d7] backdrop-blur-md" />
          <div className="min-w-0 flex-1 space-y-3">
            <div className="h-4 w-24 animate-pulse rounded-full bg-[#eee3d7]/70 backdrop-blur-md" />
            <div className="space-y-2 rounded-[34px] rounded-tl-md bg-white/60 px-6 py-5 shadow-sm ring-1 ring-[#eee3d7] backdrop-blur-md">
              <div className="h-4 w-10/12 animate-pulse rounded-full bg-[#eee3d7]/80" />
              <div className="h-4 w-5/12 animate-pulse rounded-full bg-[#eee3d7]/70" />
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (shouldShowEmptyState) {
    return <AiChatEmptyState />;
  }

  return (
    <div className="mx-auto flex w-full max-w-230 flex-col gap-8 px-2 pb-26 pt-2 max-sm:pb-40">
      <div ref={loadMoreRef} className="h-1" />

      {isFetchingMore && (
        <p className="text-center footnote2 text-um-lilacAsh">이전 대화를 불러오는 중입니다.</p>
      )}

      {messages.map((message) => (
        <div
          key={message.messageId}
          ref={(element) => setMessageElement(message.messageId, element)}
        >
          <AiChatMessage
            message={message}
            selectedOptionValue={selectedOptionByMessageId[message.messageId]}
            onSelectOption={onSelectOption}
          />
        </div>
      ))}

      <div ref={bottomRef} className="h-1" />
    </div>
  );
}

export default AiChatConversation;

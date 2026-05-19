import logoImage from "@/assets/images/logo.webp";
import AiChatComposer from "@/features/ai-chat/components/AiChatComposer";
import AiChatConversation from "@/features/ai-chat/components/AiChatConversation";
import AiChatSidebar from "@/features/ai-chat/components/AiChatSidebar";
import { useAiChatController } from "@/features/ai-chat/hooks/useAiChatController";
import { AnimatePresence, motion } from "framer-motion";
import { PanelLeftOpen } from "lucide-react";
import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

function AiChatScreen() {
  const navigate = useNavigate();
  const [selectedOptionByMessageId, setSelectedOptionByMessageId] = useState<Record<string, string>>(
    {},
  );
  const selectedOptionByMessageIdRef = useRef<Record<string, string>>({});
  const {
    activeSessionId,
    createRoom,
    draft,
    draftError,
    hasNextPage,
    isAsking,
    isFetchingNextPage,
    isMessagesLoading,
    isResolvingInitialRoom,
    isTabletOrBelow,
    liquorType,
    loadMoreMessages,
    messages,
    prefetchRoom,
    removeRoom,
    renameRoom,
    rooms,
    roomsLoading,
    scrollContainerRef,
    selectRoom,
    sendQuestion,
    setDraft,
    setLiquorType,
    setSidebarOpen,
    shouldShowEmptyState,
    sidebarOpen,
    toggleSidebar,
  } = useAiChatController();

  const composer = (
    <AiChatComposer
      draft={draft}
      disabled={draft.length === 0}
      errorMessage={draftError}
      locked={isAsking}
      liquorType={liquorType}
      onChangeDraft={setDraft}
      onChangeLiquorType={setLiquorType}
      onSubmit={() => void sendQuestion(draft)}
    />
  );
  const handleSelectOption = (messageId: string, value: string) => {
    if (selectedOptionByMessageIdRef.current[messageId] !== undefined) {
      return;
    }

    selectedOptionByMessageIdRef.current = {
      ...selectedOptionByMessageIdRef.current,
      [messageId]: value,
    };

    setSelectedOptionByMessageId((prev) => {
      if (prev[messageId] !== undefined) {
        return prev;
      }

      return {
        ...prev,
        [messageId]: value,
      };
    });

    void sendQuestion(value);
  };
  const contentOffsetClass = !isTabletOrBelow && sidebarOpen ? "ml-[320px]" : "";
  const composerPositionClass =
    !isTabletOrBelow && sidebarOpen
      ? "fixed bottom-5 left-[320px] right-0 z-10"
      : "fixed bottom-5 left-0 right-0 z-10";

  return (
    <div className="h-dvh overflow-hidden bg-[linear-gradient(180deg,#fffcf8_0%,#fffdfb_100%)] text-um-txtblack">
      <div className="flex h-full min-h-0">
        {isTabletOrBelow && sidebarOpen && (
          <button
            type="button"
            aria-label="사이드바 닫기"
            className="fixed inset-0 z-20 bg-um-txtblack/15 xl:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        <AnimatePresence initial={false}>
          {sidebarOpen && (
            <motion.div
              initial={{ x: -24, opacity: 0 }}
              animate={{ x: 0, opacity: 1 }}
              exit={{ x: -24, opacity: 0 }}
              transition={{ duration: 0.2 }}
              className="fixed inset-y-0 left-0 z-30"
            >
              <AiChatSidebar
                rooms={rooms}
                activeSessionId={activeSessionId}
                isLoading={roomsLoading}
                onSelectRoom={selectRoom}
                onPrefetchRoom={prefetchRoom}
                onRenameRoom={renameRoom}
                onDeleteRoom={removeRoom}
                onCreateRoom={createRoom}
                onToggleSidebar={toggleSidebar}
              />
            </motion.div>
          )}
        </AnimatePresence>

        <div className={`relative flex h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden ${contentOffsetClass}`}>
          <div className="pointer-events-none absolute inset-x-0 top-0 h-90 bg-[radial-gradient(circle_at_56%_34%,rgba(255,244,190,0.42)_0%,rgba(255,255,255,0)_55%)]" />

          <header className="relative z-10 flex shrink-0 items-start justify-between bg-transparent px-2 pb-2 pt-4 lg:px-10">
            <div className="flex items-center gap-4">
              {!sidebarOpen && (
                <button
                  type="button"
                  onClick={toggleSidebar}
                  className="grid size-11 place-items-center rounded-2xl text-um-lilacAsh transition hover:bg-um-rice hover:text-um-chocoBrown"
                  aria-label="사이드바 열기"
                >
                  <PanelLeftOpen className="size-7 stroke-[1.7]" />
                </button>
              )}
            </div>

            <img
              src={logoImage}
              alt="우망주"
              className="h-12 w-auto cursor-pointer object-contain hover:bg-[#f0e7d1] rounded-2xl px-2"
              onClick={() => navigate("/")}
            />

            <div className="w-11" />
          </header>

          <section className="relative z-10 flex min-h-0 flex-1 flex-col overflow-hidden">
            <div ref={scrollContainerRef} className="min-h-0 flex-1 overflow-y-auto px-2 lg:px-10">
              <AiChatConversation
                messages={messages}
                isLoading={isMessagesLoading || isResolvingInitialRoom}
                isNewChat={!activeSessionId}
                activeSessionId={activeSessionId}
                hasMore={hasNextPage}
                isFetchingMore={isFetchingNextPage}
                scrollContainerRef={scrollContainerRef}
                onLoadMore={loadMoreMessages}
                selectedOptionByMessageId={selectedOptionByMessageId}
                onSelectOption={handleSelectOption}
                emptyComposer={composer}
              />
            </div>
          </section>
        </div>

        {!shouldShowEmptyState && <div className={composerPositionClass}>{composer}</div>}
      </div>
    </div>
  );
}

export default AiChatScreen;

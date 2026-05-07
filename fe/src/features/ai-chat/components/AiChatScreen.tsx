import logoImage from "@/assets/images/logo.png";
import AiChatComposer from "@/features/ai-chat/components/AiChatComposer";
import AiChatConversation from "@/features/ai-chat/components/AiChatConversation";
import AiChatSidebar from "@/features/ai-chat/components/AiChatSidebar";
import { useAskChat, useChatMessages, useChatRooms } from "@/features/ai-chat/hooks/useAiChat";
import { useAiChatStore } from "@/features/ai-chat/store/useAiChatStore";
import type { ChatMessage } from "@/features/ai-chat/types";
import { AnimatePresence, motion } from "framer-motion";
import { PanelLeftOpen } from "lucide-react";
import { useEffect, useMemo, useRef, useState, useTransition } from "react";
import { useNavigate } from "react-router-dom";

function createPendingUserMessage(question: string, sessionId: string | null): ChatMessage {
  return {
    sessionId,
    messageId: `local-${Date.now()}`,
    role: "user",
    content: question,
    timestamp: new Date().toISOString(),
    relatedRecipeIds: [],
    isPending: true,
  };
}

function AiChatScreen() {
  const [draft, setDraft] = useState("");
  const [pendingMessage, setPendingMessage] = useState<ChatMessage | null>(null);
  const [isTabletOrBelow, setIsTabletOrBelow] = useState(false);
  const [isPending, startTransition] = useTransition();
  const { activeSessionId, sidebarOpen, setActiveSession, setSidebarOpen, toggleSidebar } =
    useAiChatStore();
  const latestSessionIdRef = useRef<string | null>(activeSessionId);
  const navigate = useNavigate();
  const roomsQuery = useChatRooms();
  const messagesQuery = useChatMessages(activeSessionId);
  const askChat = useAskChat();

  const rooms = useMemo(() => roomsQuery.data ?? [], [roomsQuery.data]);
  const shouldShowEmptyState = !activeSessionId && !pendingMessage;
  const messages = useMemo(() => {
    const fetchedMessages = messagesQuery.data?.flatMessages ?? [];

    if (!pendingMessage) {
      return fetchedMessages;
    }

    if (pendingMessage.sessionId === activeSessionId) {
      return [...fetchedMessages, pendingMessage];
    }

    if (!activeSessionId && !pendingMessage.sessionId) {
      return [pendingMessage];
    }

    return fetchedMessages;
  }, [activeSessionId, messagesQuery.data?.flatMessages, pendingMessage]);

  useEffect(() => {
    latestSessionIdRef.current = activeSessionId;
  }, [activeSessionId]);

  useEffect(() => {
    const mediaQuery = window.matchMedia("(max-width: 1024px)");

    const syncLayout = (matches: boolean) => {
      setIsTabletOrBelow(matches);
      setSidebarOpen(!matches);
    };

    syncLayout(mediaQuery.matches);

    const handleChange = (event: MediaQueryListEvent) => {
      syncLayout(event.matches);
    };

    mediaQuery.addEventListener("change", handleChange);

    return () => {
      mediaQuery.removeEventListener("change", handleChange);
    };
  }, [setSidebarOpen]);

  const handleCreateRoom = () => {
    setPendingMessage(null);
    latestSessionIdRef.current = null;
    setActiveSession(null);

    if (isTabletOrBelow) {
      setSidebarOpen(false);
    }
  };

  const handleSelectRoom = (sessionId: string) => {
    setPendingMessage(null);
    latestSessionIdRef.current = sessionId;
    setActiveSession(sessionId);

    if (isTabletOrBelow) {
      setSidebarOpen(false);
    }
  };

  const handleSend = async () => {
    const question = draft.trim();

    if (!question || askChat.isPending) {
      return;
    }

    const currentSessionId = latestSessionIdRef.current;
    startTransition(() => setDraft(""));
    setPendingMessage(createPendingUserMessage(question, currentSessionId));

    try {
      const answer = await askChat.mutateAsync({
        sessionId: currentSessionId,
        question,
      });
      const nextSessionId = answer.sessionId ?? currentSessionId;

      if (nextSessionId) {
        latestSessionIdRef.current = nextSessionId;
        setActiveSession(nextSessionId);
      }
    } finally {
      setPendingMessage(null);
    }
  };

  const composer = (
    <AiChatComposer
      draft={draft}
      disabled={!draft.trim() || askChat.isPending || isPending}
      onChangeDraft={setDraft}
      onSubmit={() => void handleSend()}
    />
  );
  const contentOffsetClass = !isTabletOrBelow && sidebarOpen ? "ml-[320px]" : "";
  const composerPositionClass =
    !isTabletOrBelow && sidebarOpen
      ? "fixed bottom-5 left-[320px] right-0 z-40"
      : "fixed bottom-5 left-0 right-0 z-40";

  return (
    <div className="min-h-screen overflow-hidden bg-[linear-gradient(180deg,#fffcf8_0%,#fffdfb_100%)] text-um-txtblack">
      <div className="flex min-h-screen">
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
                isLoading={roomsQuery.isLoading}
                onSelectRoom={handleSelectRoom}
                onCreateRoom={handleCreateRoom}
                onToggleSidebar={toggleSidebar}
              />
            </motion.div>
          )}
        </AnimatePresence>

        <div className={`relative flex min-h-screen min-w-0 flex-1 flex-col ${contentOffsetClass}`}>
          <div className="pointer-events-none absolute inset-x-0 top-0 h-90 bg-[radial-gradient(circle_at_56%_34%,rgba(255,244,190,0.42)_0%,rgba(255,255,255,0)_55%)]" />

          <header className="relative z-10 flex items-start justify-between px-6 pb-2 pt-7 lg:px-10">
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
              className="h-16.5 w-auto cursor-pointer object-contain"
              onClick={() => navigate("/")}
            />

            <div className="w-11" />
          </header>

          <section className="relative z-10 flex min-h-0 flex-1 flex-col overflow-hidden">
            <div className="min-h-0 flex-1 overflow-y-auto px-5 lg:px-10">
              <AiChatConversation
                messages={messages}
                isLoading={messagesQuery.isLoading}
                isNewChat={!activeSessionId}
                hasMore={messagesQuery.hasNextPage}
                isFetchingMore={messagesQuery.isFetchingNextPage}
                onLoadMore={() => void messagesQuery.fetchNextPage()}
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

import { useCallback, useEffect, useMemo, useRef, useState, useTransition } from "react";

import { useAskChat } from "@/features/ai-chat/hooks/useAskChat";
import { useChatMessages } from "@/features/ai-chat/hooks/useChatMessages";
import { useChatRooms } from "@/features/ai-chat/hooks/useChatRooms";
import { useResponsiveChatSidebar } from "@/features/ai-chat/hooks/useResponsiveChatSidebar";
import { useAiChatStore } from "@/features/ai-chat/store/useAiChatStore";
import type { ChatMessage } from "@/features/ai-chat/types";
import {
  createErrorAssistantMessage,
  createPendingAssistantMessage,
  createPendingUserMessage,
  mergeFetchedAndPendingMessages,
  toChatMessage,
} from "@/features/ai-chat/utils/chatMessage";
import { debugAiChat } from "@/features/ai-chat/utils/chatDebug";

export function useAiChatController() {
  const [draft, setDraft] = useState("");
  const [pendingMessages, setPendingMessages] = useState<ChatMessage[]>([]);
  const [isPending, startTransition] = useTransition();
  const { activeSessionId, sidebarOpen, setActiveSession, setSidebarOpen, toggleSidebar } =
    useAiChatStore();
  const latestSessionIdRef = useRef<string | null>(activeSessionId);
  const scrollContainerRef = useRef<HTMLDivElement | null>(null);
  const roomsQuery = useChatRooms();
  const messagesQuery = useChatMessages(activeSessionId);
  const askChat = useAskChat();
  const isTabletOrBelow = useResponsiveChatSidebar(setSidebarOpen);
  const {
    data: messagesData,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
    isLoading: isMessagesLoading,
  } = messagesQuery;

  const rooms = useMemo(() => roomsQuery.data ?? [], [roomsQuery.data]);
  const shouldShowEmptyState = !activeSessionId && pendingMessages.length === 0;
  const messages = useMemo(
    () =>
      mergeFetchedAndPendingMessages(
        messagesData?.flatMessages ?? [],
        pendingMessages,
        activeSessionId
      ),
    [activeSessionId, messagesData?.flatMessages, pendingMessages]
  );

  useEffect(() => {
    latestSessionIdRef.current = activeSessionId;
  }, [activeSessionId]);

  const closeSidebarOnTablet = useCallback(() => {
    if (isTabletOrBelow) {
      setSidebarOpen(false);
    }
  }, [isTabletOrBelow, setSidebarOpen]);

  const createRoom = useCallback(() => {
    setPendingMessages([]);
    latestSessionIdRef.current = null;
    setActiveSession(null);
    closeSidebarOnTablet();
  }, [closeSidebarOnTablet, setActiveSession]);

  const selectRoom = useCallback(
    (sessionId: string) => {
      setPendingMessages([]);
      latestSessionIdRef.current = sessionId;
      setActiveSession(sessionId);
      closeSidebarOnTablet();
    },
    [closeSidebarOnTablet, setActiveSession]
  );

  const sendQuestion = useCallback(
    async (question: string) => {
      const nextQuestion = question.trim();

      if (!nextQuestion || askChat.isPending) {
        return;
      }

      const currentSessionId = latestSessionIdRef.current;

      startTransition(() => setDraft(""));
      setPendingMessages([
        createPendingUserMessage(nextQuestion, currentSessionId),
        createPendingAssistantMessage(currentSessionId),
      ]);

      try {
        const answer = await askChat.mutateAsync({
          sessionId: currentSessionId,
          question: nextQuestion,
        });
        const nextSessionId = answer.sessionId ?? currentSessionId;

        if (nextSessionId) {
          latestSessionIdRef.current = nextSessionId;
          setActiveSession(nextSessionId);
        }

        const answerMessage = toChatMessage(answer, nextSessionId);

        setPendingMessages((messages) =>
          messages.map((message) => {
            if (message.role === "user") {
              return {
                ...message,
                sessionId: nextSessionId,
                isPending: false,
                status: "sent",
              };
            }

            if (message.role === "assistant" && message.status === "pending") {
              return answerMessage;
            }

            return {
              ...message,
              sessionId: message.sessionId ?? nextSessionId,
            };
          })
        );
      } catch {
        const fallbackSessionId = latestSessionIdRef.current ?? currentSessionId;
        const fallbackAssistantMessage = createErrorAssistantMessage(fallbackSessionId);

        setPendingMessages((messages) =>
          messages.map((message) => {
            if (message.role === "user") {
              return {
                ...message,
                sessionId: message.sessionId ?? fallbackSessionId,
                isPending: false,
                status: "sent",
              };
            }

            if (message.role === "assistant" && message.status === "pending") {
              return fallbackAssistantMessage;
            }

            return message;
          })
        );
      }
    },
    [askChat, setActiveSession]
  );

  const loadMoreMessages = useCallback(() => {
    debugAiChat("loadMore requested by controller", {
      hasNextPage,
      isFetchingNextPage,
      activeSessionId,
    });

    if (!hasNextPage || isFetchingNextPage) {
      return;
    }

    return fetchNextPage();
  }, [activeSessionId, fetchNextPage, hasNextPage, isFetchingNextPage]);

  return {
    activeSessionId,
    draft,
    isAsking: askChat.isPending || isPending,
    isMessagesLoading,
    isFetchingNextPage,
    hasNextPage,
    isTabletOrBelow,
    messages,
    rooms,
    roomsLoading: roomsQuery.isLoading,
    scrollContainerRef,
    shouldShowEmptyState,
    setDraft,
    createRoom,
    loadMoreMessages,
    selectRoom,
    sendQuestion,
    sidebarOpen,
    setSidebarOpen,
    toggleSidebar,
  };
}

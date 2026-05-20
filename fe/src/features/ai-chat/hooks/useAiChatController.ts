import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";

import { useAskChat } from "@/features/ai-chat/hooks/useAskChat";
import { useChatMessages } from "@/features/ai-chat/hooks/useChatMessages";
import { useChatRooms } from "@/features/ai-chat/hooks/useChatRooms";
import { useDeleteChatRoom } from "@/features/ai-chat/hooks/useDeleteChatRoom";
import { usePrefetchChatMessages } from "@/features/ai-chat/hooks/usePrefetchChatMessages";
import { useResponsiveChatSidebar } from "@/features/ai-chat/hooks/useResponsiveChatSidebar";
import { useUpdateChatRoomTitle } from "@/features/ai-chat/hooks/useUpdateChatRoomTitle";
import { useAiChatStore } from "@/features/ai-chat/store/useAiChatStore";
import type { ChatMessage, LiquorType } from "@/features/ai-chat/types";
import {
  createErrorAssistantMessage,
  createPendingAssistantMessage,
  createPendingUserMessage,
  mergeFetchedAndPendingMessages,
  toChatMessage,
} from "@/features/ai-chat/utils/chatMessage";
import { getChatErrorMessage } from "@/features/ai-chat/utils/chatError";
import { getChatRoomKey } from "@/features/ai-chat/utils/chatRoomKey";
import {
  limitChatQuestion,
  limitChatRoomTitle,
  validateChatRoomTitle,
  validateChatQuestion,
} from "@/features/ai-chat/utils/chatValidation";
import { useToast } from "@/shared/context/ToastContext";

type DraftByRoom = Record<string, string>;
type ErrorByRoom = Record<string, string | null>;
type PendingByRoom = Record<string, boolean>;
type PendingMessagesByRoom = Record<string, ChatMessage[]>;

export function useAiChatController() {
  const navigate = useNavigate();
  const location = useLocation();
  const { sessionId: routeSessionId } = useParams();
  const { showToast } = useToast();
  const isManualNewChatRouteState =
    (location.state as { isManualNewChat?: boolean } | null)?.isManualNewChat === true;
  const [draftByRoom, setDraftByRoom] = useState<DraftByRoom>({});
  const [draftErrorByRoom, setDraftErrorByRoom] = useState<ErrorByRoom>({});
  const [pendingByRoom, setPendingByRoom] = useState<PendingByRoom>({});
  const [pendingMessagesByRoom, setPendingMessagesByRoom] =
    useState<PendingMessagesByRoom>({});
  const [isManualNewChat, setIsManualNewChat] = useState(false);
  const [liquorType, setLiquorType] = useState<LiquorType>("traditional");
  const { activeSessionId, sidebarOpen, setActiveSession, setSidebarOpen, toggleSidebar } =
    useAiChatStore();
  const currentSessionId = routeSessionId ?? null;
  const latestSessionIdRef = useRef<string | null>(currentSessionId);
  const scrollContainerRef = useRef<HTMLDivElement | null>(null);
  const roomsQuery = useChatRooms();
  const messagesQuery = useChatMessages(currentSessionId);
  const prefetchChatMessages = usePrefetchChatMessages();
  const askChat = useAskChat();
  const updateRoomTitle = useUpdateChatRoomTitle();
  const deleteRoom = useDeleteChatRoom();
  const isTabletOrBelow = useResponsiveChatSidebar(setSidebarOpen);
  const {
    data: messagesData,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
    isLoading: isMessagesLoading,
  } = messagesQuery;
  const activeRoomKey = getChatRoomKey(currentSessionId);
  const currentPendingMessages = useMemo(
    () => pendingMessagesByRoom[activeRoomKey] ?? [],
    [activeRoomKey, pendingMessagesByRoom]
  );
  const isCurrentRoomAsking = pendingByRoom[activeRoomKey] ?? false;
  const draft = draftByRoom[activeRoomKey] ?? "";
  const draftError = draftErrorByRoom[activeRoomKey] ?? null;

  const rooms = useMemo(() => roomsQuery.data ?? [], [roomsQuery.data]);
  const recentRoom = rooms[0];
  const isManualNewChatRef = useRef(isManualNewChatRouteState);
  const shouldKeepNewChatOpen = isManualNewChat || isManualNewChatRouteState;
  const isPlainChatEntry = !routeSessionId && !shouldKeepNewChatOpen;
  const hasPendingCurrentRoomMessages = currentPendingMessages.length > 0;
  const isResolvingInitialRoom =
    isPlainChatEntry &&
    !currentSessionId &&
    !hasPendingCurrentRoomMessages &&
    !isCurrentRoomAsking &&
    (roomsQuery.isLoading || roomsQuery.isPending || roomsQuery.isFetching || Boolean(recentRoom));
  const shouldShowEmptyState =
    !isResolvingInitialRoom && !currentSessionId && currentPendingMessages.length === 0;
  const messages = useMemo(
    () =>
      mergeFetchedAndPendingMessages(
        messagesData?.flatMessages ?? [],
        currentPendingMessages,
        currentSessionId
      ),
    [currentSessionId, currentPendingMessages, messagesData?.flatMessages]
  );

  useEffect(() => {
    latestSessionIdRef.current = currentSessionId;

    if (activeSessionId !== currentSessionId) {
      setActiveSession(currentSessionId);
    }
  }, [activeSessionId, currentSessionId, setActiveSession]);

  useEffect(() => {
    if (routeSessionId) {
      isManualNewChatRef.current = false;
      setIsManualNewChat(false);
    }
  }, [routeSessionId]);

  useEffect(() => {
    if (!routeSessionId && isManualNewChatRouteState) {
      isManualNewChatRef.current = true;
      setIsManualNewChat(true);
    }
  }, [isManualNewChatRouteState, routeSessionId]);

  useEffect(() => {
    if (
      !isPlainChatEntry ||
      currentSessionId ||
      hasPendingCurrentRoomMessages ||
      isCurrentRoomAsking ||
      roomsQuery.isLoading ||
      roomsQuery.isPending
    ) {
      return;
    }

    if (!recentRoom) {
      return;
    }

    let isActive = true;

    void prefetchChatMessages(recentRoom.sessionId).finally(() => {
      if (isActive && !isManualNewChatRef.current) {
        navigate(`/chatbot/${recentRoom.sessionId}`, { replace: true });
      }
    });

    return () => {
      isActive = false;
    };
  }, [
    currentSessionId,
    hasPendingCurrentRoomMessages,
    isPlainChatEntry,
    isCurrentRoomAsking,
    navigate,
    prefetchChatMessages,
    recentRoom,
    roomsQuery.isLoading,
    roomsQuery.isPending,
  ]);

  const closeSidebarOnTablet = useCallback(() => {
    if (isTabletOrBelow) {
      setSidebarOpen(false);
    }
  }, [isTabletOrBelow, setSidebarOpen]);

  const clearRoomDraft = useCallback((roomKey: string) => {
    setDraftByRoom((drafts) => ({
      ...drafts,
      [roomKey]: "",
    }));
    setDraftErrorByRoom((errors) => ({
      ...errors,
      [roomKey]: null,
    }));
  }, []);

  const createRoom = useCallback(() => {
    isManualNewChatRef.current = true;
    setIsManualNewChat(true);
    latestSessionIdRef.current = null;
    setActiveSession(null);
    navigate("/chatbot", { state: { isManualNewChat: true } });
    closeSidebarOnTablet();
  }, [closeSidebarOnTablet, navigate, setActiveSession]);

  const selectRoom = useCallback(
    (sessionId: string) => {
      isManualNewChatRef.current = false;
      setIsManualNewChat(false);
      latestSessionIdRef.current = sessionId;
      setActiveSession(sessionId);
      navigate(`/chatbot/${sessionId}`);
      closeSidebarOnTablet();
    },
    [closeSidebarOnTablet, navigate, setActiveSession]
  );

  const prefetchRoom = useCallback(
    (sessionId: string) => {
      void prefetchChatMessages(sessionId);
    },
    [prefetchChatMessages]
  );

  const renameRoom = useCallback(
    (sessionId: string, title: string) => {
      const nextTitle = limitChatRoomTitle(title).trim();

      if (validateChatRoomTitle(nextTitle)) {
        return;
      }

      updateRoomTitle.mutate({ sessionId, title: nextTitle });
    },
    [updateRoomTitle]
  );

  const removeRoom = useCallback(
    (sessionId: string) => {
      deleteRoom.mutate(sessionId, {
        onSuccess: () => {
          if (sessionId !== currentSessionId) {
            return;
          }

          latestSessionIdRef.current = null;
          setActiveSession(null);
          setIsManualNewChat(false);
          navigate("/chatbot", { replace: true });
        },
      });
    },
    [currentSessionId, deleteRoom, navigate, setActiveSession]
  );

  const updateDraft = useCallback(
    (value: string) => {
      setDraftByRoom((drafts) => ({
        ...drafts,
        [activeRoomKey]: limitChatQuestion(value),
      }));
      setDraftErrorByRoom((errors) => ({
        ...errors,
        [activeRoomKey]: null,
      }));
    },
    [activeRoomKey]
  );

  const sendQuestion = useCallback(
    async (question: string) => {
      const currentSessionId = latestSessionIdRef.current;
      const currentRoomKey = getChatRoomKey(currentSessionId);
      const limitedQuestion = limitChatQuestion(question);
      const validationMessage = validateChatQuestion(limitedQuestion);

      if (validationMessage) {
        setDraftErrorByRoom((errors) => ({
          ...errors,
          [currentRoomKey]: validationMessage,
        }));
        return;
      }

      if (pendingByRoom[currentRoomKey]) {
        return;
      }

      const nextQuestion = limitedQuestion.trim();

      clearRoomDraft(currentRoomKey);
      setPendingByRoom((pending) => ({
        ...pending,
        [currentRoomKey]: true,
      }));
      setPendingMessagesByRoom((messagesByRoom) => ({
        ...messagesByRoom,
        [currentRoomKey]: [
          createPendingUserMessage(nextQuestion, currentSessionId),
          createPendingAssistantMessage(currentSessionId),
        ],
      }));

      try {
        const answer = await askChat.mutateAsync({
          sessionId: currentSessionId,
          question: nextQuestion,
          liquorType,
        });
        const nextSessionId = answer.sessionId ?? currentSessionId;
        const nextRoomKey = getChatRoomKey(nextSessionId);
        const answerMessage = toChatMessage(answer, nextSessionId);
        const shouldMoveNewChatToCreatedRoom =
          currentSessionId === null && nextSessionId && latestSessionIdRef.current === null;
        const isViewingAnsweredSession =
          Boolean(nextSessionId) && latestSessionIdRef.current === nextSessionId;

        if (shouldMoveNewChatToCreatedRoom) {
          latestSessionIdRef.current = nextSessionId;
          setActiveSession(nextSessionId);
          navigate(`/chatbot/${nextSessionId}`, { replace: true });
        } else if (nextSessionId && !isViewingAnsweredSession) {
          showToast("AI 답변이 도착했어요.", "info", {
            onClick: () => {
              latestSessionIdRef.current = nextSessionId;
              setActiveSession(nextSessionId);
              navigate(`/chatbot/${nextSessionId}`);
            },
          });
        }

        setPendingMessagesByRoom((messagesByRoom) => {
          const currentMessages = messagesByRoom[currentRoomKey] ?? [];
          const nextMessages = currentMessages.map((message) => {
            if (message.role === "user") {
              return {
                ...message,
                sessionId: nextSessionId,
                isPending: false,
                status: "sent" as const,
              };
            }

            if (message.role === "assistant" && message.status === "pending") {
              return answerMessage;
            }

            return {
              ...message,
              sessionId: message.sessionId ?? nextSessionId,
            };
          });
          const nextMessagesByRoom = { ...messagesByRoom };

          if (currentRoomKey !== nextRoomKey) {
            delete nextMessagesByRoom[currentRoomKey];
          }

          nextMessagesByRoom[nextRoomKey] = nextMessages;

          return nextMessagesByRoom;
        });
      } catch (error) {
        const fallbackSessionId = latestSessionIdRef.current ?? currentSessionId;
        const fallbackAssistantMessage = createErrorAssistantMessage(
          fallbackSessionId,
          getChatErrorMessage(error)
        );

        setPendingMessagesByRoom((messagesByRoom) => ({
          ...messagesByRoom,
          [currentRoomKey]: (messagesByRoom[currentRoomKey] ?? []).map((message) => {
            if (message.role === "user") {
              return {
                ...message,
                sessionId: message.sessionId ?? fallbackSessionId,
                isPending: false,
                status: "sent" as const,
              };
            }

            if (message.role === "assistant" && message.status === "pending") {
              return fallbackAssistantMessage;
            }

            return message;
          }),
        }));
      } finally {
        setPendingByRoom((pending) => ({
          ...pending,
          [currentRoomKey]: false,
        }));
      }
    },
    [askChat, clearRoomDraft, liquorType, navigate, pendingByRoom, setActiveSession, showToast]
  );

  const loadMoreMessages = useCallback(() => {
    if (!hasNextPage || isFetchingNextPage) {
      return;
    }

    return fetchNextPage();
  }, [fetchNextPage, hasNextPage, isFetchingNextPage]);

  return {
    activeSessionId: currentSessionId,
    draft,
    draftError,
    isAsking: isCurrentRoomAsking,
    isResolvingInitialRoom,
    isMessagesLoading,
    liquorType,
    isFetchingNextPage,
    hasNextPage,
    isTabletOrBelow,
    messages,
    rooms,
    roomsLoading: roomsQuery.isLoading,
    scrollContainerRef,
    shouldShowEmptyState,
    setDraft: updateDraft,
    setLiquorType,
    createRoom,
    loadMoreMessages,
    prefetchRoom,
    removeRoom,
    renameRoom,
    selectRoom,
    sendQuestion,
    sidebarOpen,
    setSidebarOpen,
    toggleSidebar,
  };
}

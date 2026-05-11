import { useCallback, useEffect, useLayoutEffect, useRef, type RefObject } from "react";

import type { ChatMessage } from "@/features/ai-chat/types";
import { debugAiChat } from "@/features/ai-chat/utils/chatDebug";

const TOP_LOAD_THRESHOLD = 80;
type UseChatScrollParams = {
  activeSessionId: string | null;
  hasMore: boolean;
  isFetchingMore: boolean;
  isLoading: boolean;
  messages: ChatMessage[];
  onLoadMore: () => Promise<unknown> | void;
  scrollContainerRef: RefObject<HTMLDivElement | null>;
};

export function useChatScroll({
  activeSessionId,
  hasMore,
  isFetchingMore,
  isLoading,
  messages,
  onLoadMore,
  scrollContainerRef,
}: UseChatScrollParams) {
  const loadMoreRef = useRef<HTMLDivElement | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const latestMessageIdRef = useRef<string | null>(null);
  const previousSessionIdRef = useRef<string | null>(null);
  const previousScrollHeightRef = useRef(0);
  const previousScrollTopRef = useRef(0);
  const shouldPreserveScrollRef = useRef(false);
  const isLoadMoreRequestedRef = useRef(false);
  const isInitialBottomReadyRef = useRef(false);
  const hasScrolledAwayFromTopRef = useRef(false);
  const initialBottomReadyTimerRef = useRef<number | null>(null);

  const scrollToBottom = useCallback(
    (behavior: ScrollBehavior = "auto") => {
      const container = scrollContainerRef.current;

      if (!container) {
        return;
      }

      const moveToBottom = () => {
        container.scrollTop = container.scrollHeight;
        bottomRef.current?.scrollIntoView({ block: "end", behavior });
      };

      requestAnimationFrame(() => {
        moveToBottom();

        if (behavior === "auto") {
          requestAnimationFrame(moveToBottom);
          window.setTimeout(moveToBottom, 80);
        }
      });
    },
    [scrollContainerRef]
  );

  useEffect(() => {
    if (!isFetchingMore) {
      isLoadMoreRequestedRef.current = false;
    }
  }, [isFetchingMore]);

  useEffect(
    () => () => {
      if (initialBottomReadyTimerRef.current !== null) {
        window.clearTimeout(initialBottomReadyTimerRef.current);
      }
    },
    []
  );

  useEffect(() => {
    const container = scrollContainerRef.current;
    const topSentinel = loadMoreRef.current;

    if (!container) {
      return;
    }

    const requestLoadMore = () => {
      debugAiChat("top load check", {
        activeSessionId,
        hasMore,
        isFetchingMore,
        isLoadMoreRequested: isLoadMoreRequestedRef.current,
        isInitialBottomReady: isInitialBottomReadyRef.current,
        hasScrolledAwayFromTop: hasScrolledAwayFromTopRef.current,
        scrollTop: container.scrollTop,
        scrollHeight: container.scrollHeight,
        clientHeight: container.clientHeight,
      });

      if (
        !hasMore ||
        isFetchingMore ||
        isLoadMoreRequestedRef.current ||
        (!isInitialBottomReadyRef.current && !hasScrolledAwayFromTopRef.current) ||
        container.scrollTop > TOP_LOAD_THRESHOLD
      ) {
        return;
      }

      previousScrollHeightRef.current = container.scrollHeight;
      previousScrollTopRef.current = container.scrollTop;
      shouldPreserveScrollRef.current = true;
      isLoadMoreRequestedRef.current = true;

      debugAiChat("top reached: calling loadMore", {
        activeSessionId,
        previousScrollHeight: previousScrollHeightRef.current,
        previousScrollTop: previousScrollTopRef.current,
      });

      void Promise.resolve(onLoadMore()).finally(() => {
        isLoadMoreRequestedRef.current = false;
      });
    };

    const handleScroll = () => {
      if (container.scrollTop > TOP_LOAD_THRESHOLD) {
        hasScrolledAwayFromTopRef.current = true;
      }

      requestLoadMore();
    };

    container.addEventListener("scroll", handleScroll, { passive: true });

    const observer = topSentinel
      ? new IntersectionObserver(
        ([entry]) => {
          if (entry.isIntersecting) {
            requestLoadMore();
          }
        },
        { root: container, rootMargin: "120px 0px 0px 0px" }
      )
      : null;

    if (topSentinel) {
      observer?.observe(topSentinel);
    }

    return () => {
      container.removeEventListener("scroll", handleScroll);
      observer?.disconnect();
    };
  }, [activeSessionId, hasMore, isFetchingMore, onLoadMore, scrollContainerRef]);

  useEffect(() => {
    const container = scrollContainerRef.current;

    if (!container || isFetchingMore || !shouldPreserveScrollRef.current) {
      return;
    }

    requestAnimationFrame(() => {
      const heightDiff = container.scrollHeight - previousScrollHeightRef.current;
      container.scrollTop = previousScrollTopRef.current + heightDiff;
      shouldPreserveScrollRef.current = false;
    });
  }, [isFetchingMore, messages.length, scrollContainerRef]);

  useLayoutEffect(() => {
    if (isLoading || messages.length === 0) {
      return;
    }

    if (previousSessionIdRef.current !== activeSessionId) {
      previousSessionIdRef.current = activeSessionId;
      latestMessageIdRef.current = messages[messages.length - 1]?.messageId ?? null;
      shouldPreserveScrollRef.current = false;
      isInitialBottomReadyRef.current = false;
      hasScrolledAwayFromTopRef.current = false;
      scrollToBottom("auto");

      if (initialBottomReadyTimerRef.current !== null) {
        window.clearTimeout(initialBottomReadyTimerRef.current);
      }

      initialBottomReadyTimerRef.current = window.setTimeout(() => {
        const container = scrollContainerRef.current;

        if (!container) {
          return;
        }

        const distanceFromBottom =
          container.scrollHeight - container.clientHeight - container.scrollTop;

        isInitialBottomReadyRef.current = distanceFromBottom <= TOP_LOAD_THRESHOLD;
        hasScrolledAwayFromTopRef.current = container.scrollTop > TOP_LOAD_THRESHOLD;

        debugAiChat("initial bottom ready checked", {
          activeSessionId,
          isInitialBottomReady: isInitialBottomReadyRef.current,
          hasScrolledAwayFromTop: hasScrolledAwayFromTopRef.current,
          scrollTop: container.scrollTop,
          scrollHeight: container.scrollHeight,
          clientHeight: container.clientHeight,
          distanceFromBottom,
        });
      }, 180);
    }
  }, [activeSessionId, isLoading, messages, scrollContainerRef, scrollToBottom]);

  useEffect(() => {
    if (isLoading || isFetchingMore || messages.length === 0) {
      return;
    }

    const latestMessageId = messages[messages.length - 1]?.messageId ?? null;

    if (latestMessageId && latestMessageId !== latestMessageIdRef.current) {
      latestMessageIdRef.current = latestMessageId;
      scrollToBottom("smooth");
    }
  }, [isFetchingMore, isLoading, messages, scrollToBottom]);

  return { bottomRef, loadMoreRef };
}

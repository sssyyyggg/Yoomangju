const AI_CHAT_DEBUG = true;

export function debugAiChat(label: string, payload?: unknown) {
  if (!AI_CHAT_DEBUG) {
    return;
  }

  console.log(`[ai-chat] ${label}`, payload ?? "");
}

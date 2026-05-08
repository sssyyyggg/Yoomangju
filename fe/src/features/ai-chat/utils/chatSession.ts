export function isValidChatSessionId(
  sessionId: string | null | undefined
): sessionId is string {
  if (!sessionId) {
    return false;
  }

  const normalized = sessionId.trim();
  return normalized.length > 0 && normalized !== "null" && normalized !== "undefined";
}

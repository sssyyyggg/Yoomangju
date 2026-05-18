import { ApiError } from "@/shared/types/commonApiType";

const DEFAULT_CHAT_ERROR_MESSAGE =
  "답변을 가져오지 못했어요. 잠시 후 다시 시도해주세요.";

export function getChatErrorMessage(error: unknown) {
  if (error instanceof ApiError && error.message.trim()) {
    return error.message;
  }

  if (error instanceof Error && error.message.trim()) {
    return error.message;
  }

  return DEFAULT_CHAT_ERROR_MESSAGE;
}

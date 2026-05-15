import {
  CHAT_QUESTION_MAX_LENGTH,
  CHAT_ROOM_TITLE_MAX_NON_SPACE_LENGTH,
} from "@/features/ai-chat/constants/chat";

const MEANINGFUL_TEXT_PATTERN = /[\p{L}\p{N}]/u;

export function limitChatQuestion(value: string) {
  return value.slice(0, CHAT_QUESTION_MAX_LENGTH);
}

export function validateChatQuestion(value: string): string | null {
  const trimmed = value.trim();

  if (!trimmed) {
    return "메시지를 입력해주세요.";
  }

  if (!MEANINGFUL_TEXT_PATTERN.test(trimmed)) {
    return "유효한 메시지를 입력해주세요.";
  }

  return null;
}

export function countNonSpaceCharacters(value: string) {
  return value.replace(/\s/g, "").length;
}

export function limitChatRoomTitle(value: string) {
  let nonSpaceCount = 0;
  let limitedValue = "";

  for (const character of value) {
    if (!/\s/.test(character)) {
      if (nonSpaceCount >= CHAT_ROOM_TITLE_MAX_NON_SPACE_LENGTH) {
        continue;
      }

      nonSpaceCount += 1;
    }

    limitedValue += character;
  }

  return limitedValue;
}

export function validateChatRoomTitle(value: string): string | null {
  const trimmed = value.trim();

  if (!trimmed) {
    return "채팅방 이름을 입력해주세요.";
  }

  if (countNonSpaceCharacters(trimmed) > CHAT_ROOM_TITLE_MAX_NON_SPACE_LENGTH) {
    return `채팅방 이름은 공백 제외 ${CHAT_ROOM_TITLE_MAX_NON_SPACE_LENGTH}자 이내로 입력해주세요.`;
  }

  return null;
}

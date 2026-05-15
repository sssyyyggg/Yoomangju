import { SendHorizonal } from "lucide-react";
import { twMerge } from "tailwind-merge";

import { CHAT_QUESTION_MAX_LENGTH } from "@/features/ai-chat/constants/chat";

const CHAT_QUESTION_COUNT_VISIBLE_LENGTH = 450;
const CHAT_QUESTION_COUNT_WARNING_LENGTH = 490;

type AiChatComposerProps = {
  draft: string;
  disabled?: boolean;
  errorMessage?: string | null;
  locked?: boolean;
  onChangeDraft: (value: string) => void;
  onSubmit: () => void;
};

function AiChatComposer({
  draft,
  disabled,
  errorMessage,
  locked = false,
  onChangeDraft,
  onSubmit,
}: AiChatComposerProps) {
  const shouldShowCount = draft.length >= CHAT_QUESTION_COUNT_VISIBLE_LENGTH;
  const isNearLimit = draft.length >= CHAT_QUESTION_COUNT_WARNING_LENGTH;
  const statusMessage =
    errorMessage ?? (shouldShowCount ? `${draft.length}/${CHAT_QUESTION_MAX_LENGTH}` : "");
  const shouldShowStatus = Boolean(statusMessage);

  return (
    <div className="mx-auto w-full max-w-260 px-5 lg:px-10">
      <div className="flex w-full items-end gap-3 rounded-[40px] border-2 border-[#ab9aaa] bg-white/95 px-5 py-4 shadow-[0_4px_20px_rgba(154,140,152,0.12)] backdrop-blur-md">
        <textarea
          value={draft}
          rows={1}
          maxLength={CHAT_QUESTION_MAX_LENGTH}
          disabled={locked}
          placeholder="대화를 입력해주세요."
          className="body2 max-h-44 min-h-10 min-w-0 flex-1 resize-none items-center bg-transparent pt-2 text-um-txtblack placeholder:text-um-lilacAsh disabled:cursor-not-allowed disabled:text-um-lilacAsh"
          onChange={(event) => onChangeDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();

              if (!locked && !disabled) {
                onSubmit();
              }
            }
          }}
        />

        <button
          type="button"
          onClick={onSubmit}
          disabled={locked || disabled}
          className="grid h-10 w-10 min-h-10 min-w-10 shrink-0 place-items-center self-end rounded-full bg-um-chocoBrown text-white transition hover:bg-um-camel disabled:cursor-not-allowed disabled:bg-um-gray"
          aria-label="메시지 보내기"
        >
          <SendHorizonal className="size-6 stroke-[2.2]" />
        </button>
      </div>
      <div className="flex h-5 items-center justify-end px-4 pt-2">
        <p
          className={twMerge(
            "shrink-0 footnote3 text-um-lilacAsh opacity-0 transition-opacity",
            shouldShowStatus && "opacity-100",
            (errorMessage || isNearLimit) && "text-red-500"
          )}
          aria-hidden={!shouldShowStatus}
          aria-live="polite"
        >
          {statusMessage}
        </p>
      </div>
    </div>
  );
}

export default AiChatComposer;

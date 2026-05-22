import { useState } from "react";

import { Check, ChevronDown, SendHorizonal } from "lucide-react";
import { twMerge } from "tailwind-merge";

import { CHAT_QUESTION_MAX_LENGTH } from "@/features/ai-chat/constants/chat";
import type { LiquorType } from "@/features/ai-chat/types";

const CHAT_QUESTION_COUNT_VISIBLE_LENGTH = 450;
const CHAT_QUESTION_COUNT_WARNING_LENGTH = 490;
const LIQUOR_TYPE_OPTIONS: { label: string; value: LiquorType }[] = [
  { label: "전통주", value: "traditional" },
  { label: "현대주", value: "modern" },
];

type AiChatComposerProps = {
  draft: string;
  disabled?: boolean;
  errorMessage?: string | null;
  locked?: boolean;
  liquorType: LiquorType;
  onChangeDraft: (value: string) => void;
  onChangeLiquorType: (value: LiquorType) => void;
  onSubmit: () => void;
};

function AiChatComposer({
  draft,
  disabled,
  errorMessage,
  locked = false,
  liquorType,
  onChangeDraft,
  onChangeLiquorType,
  onSubmit,
}: AiChatComposerProps) {
  const [isLiquorTypeOpen, setIsLiquorTypeOpen] = useState(false);
  const shouldShowCount = draft.length >= CHAT_QUESTION_COUNT_VISIBLE_LENGTH;
  const isNearLimit = draft.length >= CHAT_QUESTION_COUNT_WARNING_LENGTH;
  const statusMessage =
    errorMessage ?? (shouldShowCount ? `${draft.length}/${CHAT_QUESTION_MAX_LENGTH}` : "");
  const shouldShowStatus = Boolean(statusMessage);
  const selectedLiquorTypeLabel =
    LIQUOR_TYPE_OPTIONS.find((option) => option.value === liquorType)?.label ?? "전통주";

  return (
    <div className="mx-auto w-full max-w-260 px-3 sm:px-5 lg:px-10">
      <div className="flex w-full items-end gap-3 rounded-[40px] border-2 border-[#ab9aaa] bg-white/95 px-5 py-4 shadow-[0_4px_20px_rgba(154,140,152,0.12)] backdrop-blur-md max-sm:flex-row max-sm:flex-wrap max-sm:items-end max-sm:gap-2 max-sm:rounded-3xl max-sm:px-4 max-sm:py-3">
        <div
          className="relative shrink-0 max-sm:w-full max-sm:basis-full"
          onBlur={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
              setIsLiquorTypeOpen(false);
            }
          }}
        >
          <button
            type="button"
            disabled={locked}
            onClick={() => setIsLiquorTypeOpen((prev) => !prev)}
            className="body2 flex h-10 w-[104px] items-center justify-between gap-2 rounded-full border border-[#eadfce] bg-um-rice px-3 font-bold text-um-chocoBrown outline-none transition hover:border-um-camel hover:bg-[#fbf2e2] focus:border-um-camel disabled:cursor-not-allowed disabled:opacity-60 max-sm:w-full"
            aria-label="술 유형 선택"
            aria-expanded={isLiquorTypeOpen}
            aria-haspopup="listbox"
          >
            <span className="min-w-0 truncate">{selectedLiquorTypeLabel}</span>
            <ChevronDown
              className={twMerge(
                "size-4 shrink-0 text-um-camel transition-transform",
                isLiquorTypeOpen && "rotate-180"
              )}
            />
          </button>

          {isLiquorTypeOpen && (
            <div
              role="listbox"
              className="absolute bottom-[calc(100%+8px)] left-0 z-20 w-[128px] overflow-hidden rounded-2xl border border-[#eadfce] bg-white py-1.5 shadow-[0_12px_32px_rgba(92,61,30,0.16)] max-sm:w-full"
            >
              {LIQUOR_TYPE_OPTIONS.map((option) => {
                const isSelected = option.value === liquorType;

                return (
                  <button
                    key={option.value}
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    className={twMerge(
                      "flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-[13px] font-bold text-um-txtblack transition hover:bg-um-rice",
                      isSelected && "bg-[#fff7e8] text-um-chocoBrown"
                    )}
                    onClick={() => {
                      onChangeLiquorType(option.value);
                      setIsLiquorTypeOpen(false);
                    }}
                  >
                    <span>{option.label}</span>
                    {isSelected && <Check className="size-4 shrink-0 text-um-camel" />}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <textarea
          value={draft}
          rows={1}
          maxLength={CHAT_QUESTION_MAX_LENGTH}
          disabled={locked}
          placeholder="대화를 입력해주세요."
          className="body2 max-h-44 min-h-10 min-w-0 flex-1 resize-none items-center bg-transparent pt-2 text-um-txtblack placeholder:text-um-lilacAsh disabled:cursor-not-allowed disabled:text-um-lilacAsh max-sm:w-auto max-sm:min-h-10 max-sm:pt-2"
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

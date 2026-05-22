import nurukImage from "@/assets/icon/nuruk.webp";
import type { ChatMessage } from "@/features/ai-chat/types";
import { copyTextToClipboard } from "@/features/ai-chat/utils/clipboard";
import {
  canCopyAssistantMessage,
  formatChatMessageTime,
  parseNumberedSelection,
} from "@/features/ai-chat/utils/chatMessage";
import { AlertCircle, ArrowUpRight, Check, Copy, Sparkles } from "lucide-react";
import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { Link } from "react-router-dom";

type AiChatMessageProps = {
  message: ChatMessage;
  selectedOptionValue?: string;
  onSelectOption?: (messageId: string, value: string) => void;
};

function AiChatMessage({ message, selectedOptionValue, onSelectOption }: AiChatMessageProps) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[78%] rounded-[28px] rounded-tr-md bg-[#f4e9dd] px-4 py-4 text-left shadow-sm lg:px-6">
          <p className="body2 whitespace-pre-wrap text-um-txtblack">{message.content}</p>
          {message.status === "sending" && (
            <p className="mt-2 footnote3 text-um-lilacAsh">전송 중</p>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex gap-4 lg:gap-2">
      <div className="grid size-12 shrink-0 place-items-center overflow-hidden rounded-full border border-[#d7b27c] bg-white shadow-sm lg:size-14">
        <img src={nurukImage} alt="AI 누룩" className="size-full object-cover" />
      </div>

      <div className="min-w-0 flex-1">
        <div className="mb-3 flex items-center gap-3">
          <p className="body3 text-um-txtblack">AI 누룩이</p>
          <span className="footnote2 text-um-lilacAsh">
            {formatChatMessageTime(message.timestamp)}
          </span>
          <AssistantStatusBadge message={message} />
        </div>

        <div className="rounded-[34px] rounded-tl-md bg-white px-6 py-4 shadow-[0_4px_16px_rgba(172,172,172,0.14)] ring-1 ring-[#eee3d7]">
          <AssistantMessageContent
            message={message}
            selectedOptionValue={selectedOptionValue}
            onSelectOption={onSelectOption}
          />
          <AssistantMessageActions message={message} />
        </div>
      </div>
    </div>
  );
}

function AssistantMessageActions({ message }: { message: ChatMessage }) {
  const [isCopied, setIsCopied] = useState(false);
  const canCopy = canCopyAssistantMessage(message);

  if (!canCopy) {
    return null;
  }

  const handleCopy = async () => {
    await copyTextToClipboard(message.content);
    setIsCopied(true);
    window.setTimeout(() => setIsCopied(false), 1400);
  };

  return (
    <div className="flex justify-end">
      <button
        type="button"
        onClick={handleCopy}
        className="inline-flex items-center gap-1 rounded-full px-2 py-1 footnote3 text-um-lilacAsh transition hover:bg-um-rice hover:text-um-chocoBrown"
        aria-label="AI 답변 복사"
      >
        {isCopied ? (
          <Check className="size-3.5 stroke-2" />
        ) : (
          <Copy className="size-3.5 stroke-2" />
        )}
        <span>{isCopied ? "복사됨" : "복사"}</span>
      </button>
    </div>
  );
}

function AssistantStatusBadge({ message }: { message: ChatMessage }) {
  if (message.status === "pending" || message.isPending) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-um-rice px-2 py-1 footnote3 text-um-chocoBrown">
        <Sparkles className="size-3" />
        답변 작성 중
      </span>
    );
  }

  if (message.status === "error") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-red-50 px-2 py-1 footnote3 text-red-600">
        <AlertCircle className="size-3" />
        오류
      </span>
    );
  }

  return null;
}

function AssistantMessageContent({
  message,
  selectedOptionValue,
  onSelectOption,
}: {
  message: ChatMessage;
  selectedOptionValue?: string;
  onSelectOption?: (messageId: string, value: string) => void;
}) {
  if (message.status === "pending" || message.isPending) {
    return (
      <div className="flex items-center gap-2 body2 text-um-lilacAsh">
        <span className="inline-flex size-2 animate-pulse rounded-full bg-um-chocoBrown" />
        답변을 준비하고 있어요.
      </div>
    );
  }

  const selection = parseNumberedSelection(message.content, message.relatedRecipeIds);

  if (selection && onSelectOption) {
    const isSelectionHandled = selectedOptionValue !== undefined;

    return (
      <div className="space-y-5">
        {selection.intro && (
          <div className="chat-markdown">
            <ReactMarkdown>{selection.intro}</ReactMarkdown>
          </div>
        )}

        <div className="grid gap-2 sm:grid-cols-2">
          {selection.options.map((option) => {
            const isSelected = selectedOptionValue === option.value;

            return (
              <button
                key={option.value}
                type="button"
                disabled={isSelectionHandled}
                onClick={() => onSelectOption(message.messageId, option.value)}
                className={`rounded-2xl border px-4 py-3 text-left body2 transition disabled:cursor-not-allowed ${
                  isSelected
                    ? "border-um-chocoBrown bg-[#f4e9dd] text-um-chocoBrown"
                    : "border-[#eadfce] bg-um-rice text-um-txtblack hover:border-um-chocoBrown hover:bg-[#f4e9dd] disabled:opacity-55 disabled:hover:border-[#eadfce] disabled:hover:bg-um-rice"
                }`}
              >
                {option.label}
              </button>
            );
          })}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="chat-markdown">
        <ReactMarkdown>{message.content}</ReactMarkdown>
      </div>
      <RecipeInfoLinks message={message} />
    </div>
  );
}

function RecipeInfoLinks({ message }: { message: ChatMessage }) {
  if (message.recipeInfos.length === 0) {
    return null;
  }

  return (
    <ul className="space-y-2 border-t border-[#eee3d7] pt-3">
      {message.recipeInfos.map((recipeInfo) => (
        <li key={`${recipeInfo.recipeId}-${recipeInfo.title}-${recipeInfo.source}`}>
          <Link
            to={`/recipes/${recipeInfo.recipeId}`}
            className="inline-flex items-center gap-1 border-b-2 border-dotted border-um-txtblack text-[15px] font-semibold leading-tight text-um-txtblack transition hover:border-um-chocoBrown hover:text-um-chocoBrown"
          >
            <span>
              {recipeInfo.title} {recipeInfo.source}
            </span>
            <ArrowUpRight className="size-3.5 shrink-0 stroke-[2.5]" />
          </Link>
        </li>
      ))}
    </ul>
  );
}

export default AiChatMessage;

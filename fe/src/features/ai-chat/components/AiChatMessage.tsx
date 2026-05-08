import nurukImage from "@/assets/icon/nuruk.png";
import type { ChatMessage } from "@/features/ai-chat/types";
import {
  formatChatMessageTime,
  parseNumberedSelection,
} from "@/features/ai-chat/utils/chatMessage";
import { AlertCircle, CircleStop, Sparkles } from "lucide-react";
import ReactMarkdown from "react-markdown";

type AiChatMessageProps = {
  message: ChatMessage;
  onSelectOption?: (value: string) => void;
};

function AiChatMessage({ message, onSelectOption }: AiChatMessageProps) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[78%] rounded-[28px] rounded-tr-md bg-[#f4e9dd] px-4 py-4 text-right shadow-sm lg:px-6">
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
        <img src={nurukImage} alt="누룩이" className="size-full object-cover" />
      </div>

      <div className="min-w-0 flex-1">
        <div className="mb-3 flex items-center gap-3">
          <p className="body3 text-um-txtblack">누룩이</p>
          <span className="footnote2 text-um-lilacAsh">
            {formatChatMessageTime(message.timestamp)}
          </span>
          <AssistantStatusBadge message={message} />
        </div>

        <div className="rounded-[34px] rounded-tl-md bg-white px-6 py-4 shadow-[0_4px_16px_rgba(172,172,172,0.14)] ring-1 ring-[#eee3d7]">
          <AssistantMessageContent message={message} onSelectOption={onSelectOption} />
        </div>
      </div>
    </div>
  );
}

function AssistantStatusBadge({ message }: { message: ChatMessage }) {
  if (message.status === "pending" || message.isPending) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-um-rice px-2 py-1 footnote3 text-um-chocoBrown">
        <Sparkles className="size-3" />
        답변 준비 중
      </span>
    );
  }

  if (message.status === "error") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-red-50 px-2 py-1 footnote3 text-red-600">
        <AlertCircle className="size-3" />
        실패
      </span>
    );
  }

  if (message.status === "canceled") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-um-gray/20 px-2 py-1 footnote3 text-um-lilacAsh">
        <CircleStop className="size-3" />
        중단됨
      </span>
    );
  }

  return null;
}

function AssistantMessageContent({
  message,
  onSelectOption,
}: {
  message: ChatMessage;
  onSelectOption?: (value: string) => void;
}) {
  if (message.status === "pending" || message.isPending) {
    return (
      <div className="flex items-center gap-2 body2 text-um-lilacAsh">
        <span className="inline-flex size-2 animate-pulse rounded-full bg-um-chocoBrown" />
        답변을 준비하고 있습니다.
      </div>
    );
  }

  const selection = parseNumberedSelection(message.content);

  if (selection && onSelectOption) {
    return (
      <div className="space-y-5">
        {selection.intro && (
          <div className="chat-markdown">
            <ReactMarkdown>{selection.intro}</ReactMarkdown>
          </div>
        )}

        <div className="grid gap-2 sm:grid-cols-2">
          {selection.options.map((option) => (
            <button
              key={option.value}
              type="button"
              onClick={() => onSelectOption(option.value)}
              className="rounded-2xl border border-[#eadfce] bg-um-rice px-4 py-3 text-left body2 text-um-txtblack transition hover:border-um-chocoBrown hover:bg-[#f4e9dd]"
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="chat-markdown">
      <ReactMarkdown>{message.content}</ReactMarkdown>
    </div>
  );
}

export default AiChatMessage;

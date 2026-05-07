import nurukImage from "@/assets/icon/nuruk.png";
import type { ChatMessage } from "@/features/ai-chat/types";
import { Sparkles } from "lucide-react";
import ReactMarkdown from "react-markdown";

type AiChatMessageProps = {
  message: ChatMessage;
};

function formatMessageTime(timestamp: string) {
  return new Intl.DateTimeFormat("ko-KR", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(timestamp));
}

function AiChatMessage({ message }: AiChatMessageProps) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[78%] rounded-[28px] rounded-tr-md bg-[#f4e9dd] px-6 py-4 text-right shadow-sm">
          <p className="body2 whitespace-pre-wrap text-um-txtblack">{message.content}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex gap-5">
      <div className="grid size-18 shrink-0 place-items-center overflow-hidden rounded-full border border-[#d7b27c] bg-white shadow-sm">
        <img src={nurukImage} alt="누룩 캐릭터" className="size-full object-cover" />
      </div>

      <div className="min-w-0 flex-1">
        <div className="mb-3 flex items-center gap-3">
          <p className="body3 text-um-txtblack">누룩이</p>
          <span className="footnote2 text-um-lilacAsh">
            {formatMessageTime(message.timestamp)}
          </span>
          {message.isPending && (
            <span className="inline-flex items-center gap-1 rounded-full bg-um-rice px-2 py-1 footnote3 text-um-chocoBrown">
              <Sparkles className="size-3" />
              답변 준비 중
            </span>
          )}
        </div>

        <div className="rounded-[34px] rounded-tl-md bg-white px-8 py-6 shadow-[0_4px_16px_rgba(172,172,172,0.14)] ring-1 ring-[#eee3d7]">
          <div className="chat-markdown">
            <ReactMarkdown>{message.content}</ReactMarkdown>
          </div>
        </div>
      </div>
    </div>
  );
}

export default AiChatMessage;

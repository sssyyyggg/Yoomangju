import { SendHorizonal } from "lucide-react";

type AiChatComposerProps = {
  draft: string;
  disabled?: boolean;
  onChangeDraft: (value: string) => void;
  onSubmit: () => void;
};

function AiChatComposer({ draft, disabled, onChangeDraft, onSubmit }: AiChatComposerProps) {
  return (
    <div className="mx-auto w-full max-w-[1040px] px-5 lg:px-10">
      <div className="flex w-full items-end gap-3 rounded-[40px] border-2 border-[#ab9aaa] bg-white/95 px-5 py-4 shadow-[0_4px_20px_rgba(154,140,152,0.12)] backdrop-blur-md">
        <textarea
          value={draft}
          rows={1}
          placeholder="궁금한 내용을 작성하세요..."
          className="body2 max-h-44 min-h-[72px] min-w-0 flex-1 resize-none bg-transparent pt-3 text-um-txtblack placeholder:text-um-lilacAsh"
          onChange={(event) => onChangeDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              onSubmit();
            }
          }}
        />

        <button
          type="button"
          onClick={onSubmit}
          disabled={disabled}
          className="grid h-16 w-16 min-h-16 min-w-16 shrink-0 place-items-center self-end rounded-full bg-um-chocoBrown text-white transition hover:bg-um-camel disabled:cursor-not-allowed disabled:bg-um-gray"
          aria-label="메시지 전송"
        >
          <SendHorizonal className="size-7 stroke-[2.2]" />
        </button>
      </div>
    </div>
  );
}

export default AiChatComposer;

import { SendHorizonal } from "lucide-react";

type AiChatComposerProps = {
  draft: string;
  disabled?: boolean;
  onChangeDraft: (value: string) => void;
  onSubmit: () => void;
};

function AiChatComposer({ draft, disabled, onChangeDraft, onSubmit }: AiChatComposerProps) {
  return (
    <div className="mx-auto w-full max-w-260 px-5 lg:px-10">
      <div className="flex w-full items-end gap-3 rounded-[40px] border-2 border-[#ab9aaa] bg-white/95 px-5 py-4 shadow-[0_4px_20px_rgba(154,140,152,0.12)] backdrop-blur-md">
        <textarea
          value={draft}
          rows={1}
          placeholder="어떤 전통주를 찾고 계신가요?"
          className="body2 max-h-44 min-h-10 min-w-0 flex-1 resize-none items-center bg-transparent pt-2 text-um-txtblack placeholder:text-um-lilacAsh"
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
          className="grid h-10 w-10 min-h-10 min-w-10 shrink-0 place-items-center self-end rounded-full bg-um-chocoBrown text-white transition hover:bg-um-camel disabled:cursor-not-allowed disabled:bg-um-gray"
          aria-label="질문 보내기"
        >
          <SendHorizonal className="size-6 stroke-[2.2]" />
        </button>
      </div>
    </div>
  );
}

export default AiChatComposer;

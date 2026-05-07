import nurukImage from "@/assets/icon/nuruk.png";
import type { ReactNode } from "react";

type AiChatEmptyStateProps = {
  composer?: ReactNode;
};

function AiChatEmptyState({ composer }: AiChatEmptyStateProps) {
  return (
    <div className="mx-auto flex min-h-full w-full max-w-5xl flex-col items-center justify-center px-4 py-10 pb-36 text-center">
      <div className="relative mb-10">
        <div className="absolute inset-0 scale-[1.6] rounded-full bg-[radial-gradient(circle,rgba(255,243,189,0.55)_0%,rgba(255,255,255,0)_70%)] blur-xl" />
        <img src={nurukImage} alt="누룩 캐릭터" className="relative z-10 w-62.5" />
      </div>

      <div className="w-full max-w-3xl rounded-[36px] border border-[#f3dbab] bg-white px-8 py-5 shadow-[0_10px_30px_rgba(245,235,224,0.5)]">
        <p className="title3 text-um-txtblack">
          어떤 전통주가 어울릴지 고민되시나요?
          <br />
          취향이나 상황을 알려주시면 AI가 추천해드릴게요.
        </p>
      </div>

      {composer ? <div className="mt-10 w-full">{composer}</div> : null}
    </div>
  );
}

export default AiChatEmptyState;

import nurukImage from "@/assets/icon/nuruk.webp";
import type { ReactNode } from "react";

type AiChatEmptyStateProps = {
  composer?: ReactNode;
};

function AiChatEmptyState({ composer }: AiChatEmptyStateProps) {
  return (
    <div className="mx-auto flex h-full min-h-0 w-full max-w-5xl flex-col items-center justify-center px-4 py-10 text-center">
      <div className="relative mb-10">
        <div className="absolute inset-0 scale-[1.6] rounded-full bg-[radial-gradient(circle,rgba(255,243,189,0.55)_0%,rgba(255,255,255,0)_70%)] blur-xl" />
        <img src={nurukImage} alt="누룩 캐릭터" className="relative z-10 w-50" />
      </div>

      <div className="w-full max-w-3xl rounded-[36px] border border-[#f3dbab] bg-white px-8 py-5 shadow-[0_10px_30px_rgba(245,235,224,0.5)]">
        <p className="body2 text-um-txtblack leading-[1.8]! break-keep">
          AI 누루와 함께 나에게 맞는 <br className="md:hidden" /> 전통주를 찾아보세요!
          <br />
          취향, 분위기, 상황을 알려주시면 <br className="md:hidden" /> 어울리는 전통주 레시피를
          추천해드릴게요.
          <br />
          현대 전통주를 검색할 때는 <br className="md:hidden" /> <strong>&quot;현대&quot;</strong>{" "}
          키워드를 함께 입력해주세요.
        </p>
      </div>

      {composer ? <div className="mt-10 w-full">{composer}</div> : null}
    </div>
  );
}

export default AiChatEmptyState;

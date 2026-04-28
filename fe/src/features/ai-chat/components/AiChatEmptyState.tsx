import nurukImage from "@/assets/icon/nuruk.png";

function AiChatEmptyState() {
  return (
    <div className="mx-auto flex min-h-full w-full max-w-5xl flex-col items-center justify-center px-4 py-10 text-center">
      <div className="relative mb-10">
        <div className="absolute inset-0 scale-[1.6] rounded-full bg-[radial-gradient(circle,rgba(255,243,189,0.55)_0%,rgba(255,255,255,0)_70%)] blur-xl" />
        <img src={nurukImage} alt="누룩 캐릭터" className="relative z-10 w-62.5" />
      </div>

      <div className="w-full max-w-3xl rounded-[36px] border border-[#f3dbab] bg-white px-8 py-5 shadow-[0_10px_30px_rgba(245,235,224,0.5)]">
        <p className="title3 text-um-txtblack">
          안녕하세요! 저는 유망주의 AI 챗봇 누루예요!
          <br />
          궁금한 내용이 있다면 물어봐주세요!
        </p>
      </div>
    </div>
  );
}

export default AiChatEmptyState;

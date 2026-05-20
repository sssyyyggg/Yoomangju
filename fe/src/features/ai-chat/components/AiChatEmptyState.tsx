import nurukImage from "@/assets/icon/nuruk.webp";

function AiChatEmptyState() {
  return (
    <div className="mx-auto flex min-h-full w-full max-w-5xl flex-col items-center justify-center px-4 pb-44 pt-6 text-center sm:pb-40 lg:pb-36">
      <div className="relative mb-10 max-sm:mb-5 max-sm:[&_img]:w-28">
        <div className="absolute inset-0 scale-[1.6] rounded-full bg-[radial-gradient(circle,rgba(255,243,189,0.55)_0%,rgba(255,255,255,0)_70%)] blur-xl" />
        <img src={nurukImage} alt="누룩 캐릭터" className="relative z-10 w-50" />
      </div>

      <div className="w-full max-w-3xl rounded-[36px] border border-[#f3dbab] bg-white px-8 py-5 shadow-[0_10px_30px_rgba(245,235,224,0.5)] max-sm:rounded-3xl max-sm:px-4 max-sm:py-4">
        <p className="body2 text-um-txtblack leading-[1.8]! break-keep max-sm:text-[13px]">
          AI 누룩이와 함께 나에게 맞는 <br className="md:hidden" /> 전통주를 찾아보세요!
          <br />
          취향, 분위기, 상황을 알려주시면 <br className="md:hidden" /> 어울리는 전통주 레시피를
          추천해드릴게요.
          <br />
          전통주와 현대주 중 원하는 종류를 <br className="md:hidden" /> 선택해 질문을 시작해보세요!
        </p>
      </div>
    </div>
  );
}

export default AiChatEmptyState;

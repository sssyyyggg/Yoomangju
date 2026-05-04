import PasswordResetForm from "@/features/auth/components/PasswordResetForm";
import AppHeader from "@/shared/components/layout/AppHeader";

const FindPasswordPage = () => {
  return (
    <>
      <AppHeader />
      <main className="flex min-h-[calc(100dvh-64px)] items-center justify-center bg-um-bggray px-5 py-10">
        <section className="flex w-full max-w-[520px] flex-col gap-7 rounded-[32px] border border-um-linen bg-white/60 p-8 shadow-[0_8px_24px_rgba(68,48,36,0.18)] backdrop-blur-md">
          <header className="flex flex-col gap-2 text-center">
            <h1 className="title1 text-um-txtblack">비밀번호 재설정</h1>
            <p className="body4 text-um-camel">
              가입한 이메일로 인증코드를 발급받아 비밀번호를 변경하세요.
            </p>
          </header>

          <PasswordResetForm />
        </section>
      </main>
    </>
  );
};

export default FindPasswordPage;

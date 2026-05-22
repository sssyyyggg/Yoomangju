import PasswordResetForm from "@/features/auth/components/PasswordResetForm";
import AppHeader from "@/shared/components/layout/AppHeader";
import { Link } from "react-router-dom";
import UMANGJU from "@/assets/images/logo.webp";

const FindPasswordPage = () => {
  return (
    <>
      <AppHeader />
      <section className="flex min-h-[calc(100dvh-4rem)] items-center justify-center bg-um-bggray p-4">
        <div className="flex w-full max-w-[440px] min-h-fit p-6 flex-col gap-6 rounded-[28px] border border-um-linen bg-white/55 shadow-[0_8px_24px_rgba(68,48,36,0.18)] backdrop-blur-md sm:max-w-200 sm:min-h-[670px] sm:p-10 sm:rounded-[42px] sm:gap-7">
          <header className="flex flex-col gap-2 text-center">
            {/* <h1 className="font-gowun text-5xl font-bold leading-none text-um-txtblack">UMANGJU</h1> */}
            <div className="flex justify-center">
              <img src={UMANGJU} alt="umangju" className="w-20" />
            </div>
            <div className="flex flex-col gap-1">
              <h2 className="text-xl leading-tight text-um-txtblack">Find PW</h2>

              <p className="text-sm leading-none text-um-camel">
                가입한 이메일로 인증코드를 발급받아 비밀번호를 변경하세요.
              </p>
            </div>
          </header>

          <div className="flex flex-col flex-1 w-full gap-6">
            <PasswordResetForm />
          </div>

          <footer className="flex flex-col justify-center gap-1 text-center text-sm text-um-camel">
            <p>
              로그인 하러가기
              <Link to="/login" className="transition-colors font-bold hover:text-um-chocoBrown">
                {" "}
                로그인
              </Link>
            </p>
          </footer>
        </div>
      </section>
    </>
  );
};

export default FindPasswordPage;

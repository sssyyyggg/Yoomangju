import type { ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import { LOGIN_API, SIGNUP_API } from "@/features/auth/constants";
import UMANGJU from "@/assets/images/logo.webp";
interface AuthLayoutProps {
  children: ReactNode;
  subtitle: string;
}

const AuthLayout = ({ children, subtitle }: AuthLayoutProps) => {
  const location = useLocation();
  const isLogin = location.pathname.includes("login");

  const linkText = isLogin ? "회원가입" : "로그인";
  const targetPath = isLogin ? SIGNUP_API : LOGIN_API;

  return (
    <section className="flex min-h-[calc(100dvh-4rem)] items-center justify-center bg-um-bggray p-4">
      <div className="flex w-full max-w-[440px] min-h-fit p-6 flex-col gap-6 rounded-[28px] border border-um-linen bg-white/55 shadow-[0_8px_24px_rgba(68,48,36,0.18)] backdrop-blur-md sm:max-w-200 sm:min-h-[670px] sm:p-10 sm:rounded-[42px] sm:gap-7">
        <header className="flex flex-col gap-2 text-center">
          {/* <h1 className="font-gowun text-5xl font-bold leading-none text-um-txtblack">UMANGJU</h1> */}
          <div className="flex justify-center">
            <img src={UMANGJU} alt="umangju" className="w-20" />
          </div>
          <div className="flex flex-col gap-1">
            <h2 className="text-xl leading-tight text-um-txtblack">
              {isLogin ? "Welcome Back" : "Create Account"}
            </h2>

            <p className="text-xl leading-none text-um-camel">{subtitle}</p>
          </div>
        </header>

        <div className="flex flex-col flex-1 w-full gap-6">{children}</div>

        <footer className="flex flex-col justify-center gap-1 text-center text-sm text-um-camel">
          <p>
            {isLogin ? "계정이 없으신가요? " : "이미 계정이 있으신가요? "}
            <Link to={targetPath} className="transition-colors font-bold hover:text-um-chocoBrown">
              {linkText}
            </Link>
          </p>
          {isLogin ? (
            <p>
              <Link to="/find-password" className="transition-colors  hover:text-um-chocoBrown">
                비밀번호를 잊으셨나요? <span className="font-bold">비밀번호 찾기</span>
              </Link>
            </p>
          ) : (
            <p></p>
          )}
        </footer>
      </div>
    </section>
  );
};

export default AuthLayout;

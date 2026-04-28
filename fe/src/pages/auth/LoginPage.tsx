import AuthLayout from "@/features/auth/components/AuthLayout";
import LoginForm from "@/features/auth/components/LoginForm";
import AppHeader from "@/shared/components/layout/AppHeader";

const LoginPage = () => {
  return (
    <>
      {/* ── 공통 네비게이션 헤더 ── */}
      <AppHeader />
      <AuthLayout subtitle="다시 만나서 반가워요!">
        <LoginForm />
      </AuthLayout>
    </>
  );
};

export default LoginPage;

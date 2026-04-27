import AuthLayout from "@/features/auth/components/AuthLayout";
import SignupForm from "@/features/auth/components/SignupForm";
import AppHeader from "@/shared/components/layout/AppHeader";

const SignupPage = () => {
  return (
    <>
      {/* ── 공통 네비게이션 헤더 ── */}
      <AppHeader />
      <AuthLayout subtitle="당신의 이야기를 시작해보세요!">
        <SignupForm />
      </AuthLayout>
    </>
  );
};

export default SignupPage;

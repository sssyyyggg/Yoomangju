import AuthLayout from "@/features/auth/components/AuthLayout";
import SignupForm from "@/features/auth/components/SignupForm";

const SignupPage = () => {
  return (
    <AuthLayout subtitle="당신의 이야기를 시작해보세요!">
      <SignupForm />
    </AuthLayout>
  );
};

export default SignupPage;

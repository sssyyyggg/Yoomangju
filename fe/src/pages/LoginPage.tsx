import AuthLayout from "@/features/auth/components/AuthLayout";
import LoginForm from "@/features/auth/components/LoginForm";

const LoginPage = () => {
  return (
    <AuthLayout subtitle="다시 만나서 반가워요!">
      <LoginForm />
    </AuthLayout>
  );
};

export default LoginPage;

import { type JSX, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useLogin } from "@/features/auth/hooks/hook";
import Button from "@/shared/components/common/Button";
import FormField from "@/shared/components/common/FormField";
import Input from "@/shared/components/common/Input";
import { ApiError } from "@/shared/types/commonApiType";

interface LoginFormValues {
  email: string;
  password: string;
}

interface LoginFormErrors {
  email?: string;
  password?: string;
  submit?: string;
}

const initialFormValues: LoginFormValues = {
  email: "",
  password: "",
};

const LoginForm = () => {
  const navigate = useNavigate();
  const loginMutation = useLogin();

  const [formValues, setFormValues] = useState<LoginFormValues>(initialFormValues);
  const [errors, setErrors] = useState<LoginFormErrors>({});

  const handleChange = (field: keyof LoginFormValues) => (value: string) => {
    setFormValues((prev) => ({
      ...prev,
      [field]: value,
    }));

    setErrors((prev) => ({
      ...prev,
      [field]: "",
      submit: "",
    }));
  };

  const handleSubmit = (
    e: Parameters<NonNullable<JSX.IntrinsicElements["form"]["onSubmit"]>>[0]
  ) => {
    e.preventDefault();

    loginMutation.mutate(formValues, {
      onSuccess: () => {
        navigate("/");
      },
      onError: (error) => {
        const message =
          error instanceof ApiError ? error.message : "로그인 중 문제가 발생했습니다.";

        setErrors((prev) => ({
          ...prev,
          submit: message,
        }));
      },
    });
  };

  return (
    <form onSubmit={handleSubmit} className="flex flex-1 flex-col w-full gap-4 px-8!">
      <div className="flex flex-col gap-8 pt-16">
        <FormField label="이메일" required error={errors.email}>
          <Input
            id="email"
            type="email"
            placeholder="이메일을 입력해주세요"
            value={formValues.email}
            onChange={handleChange("email")}
            autoComplete="email"
            error={!!errors.email}
          />
        </FormField>

        <FormField label="비밀번호" required error={errors.password}>
          <Input
            id="password"
            type="password"
            placeholder="비밀번호를 입력해주세요"
            value={formValues.password}
            onChange={handleChange("password")}
            autoComplete="current-password"
            error={!!errors.password}
          />
        </FormField>

        {errors.submit ? <p className="footnote4 text-um-red">{errors.submit}</p> : null}
      </div>

      <div className="px-5 pt-8 pb-2 mt-auto">
        <Button
          type="submit"
          disabled={loginMutation.isPending}
          display="block"
          htmlStyle={
            {
              "--button-background-color": "var(--color-um-camel)",
              "--button-color": "#ffffff",
            } as React.CSSProperties
          }
          className="shadow-md transition-opacity hover:opacity-90"
        >
          {loginMutation.isPending ? "로그인 중..." : "로그인"}
        </Button>
      </div>
    </form>
  );
};

export default LoginForm;

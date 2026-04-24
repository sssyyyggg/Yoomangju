import { type ChangeEvent, type JSX, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useLogin } from "@/features/auth/hooks/hook";
import Button from "@/shared/components/common/Button";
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

  const handleChange = (field: keyof LoginFormValues) => (e: ChangeEvent<HTMLInputElement>) => {
    const { value } = e.target;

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
        navigate("/main");
      },
      onError: (error) => {
        const message =
          error instanceof ApiError ? error.message : "로그인 중 오류가 발생했습니다.";

        setErrors((prev) => ({
          ...prev,
          submit: message,
        }));
      },
    });
  };

  return (
    <form onSubmit={handleSubmit} className="mt-16 flex flex-1 flex-col">
      <div className="flex flex-col gap-10 px-2.5">
        <Input
          id="email"
          label="이메일"
          type="email"
          placeholder="이메일을 작성해주세요"
          value={formValues.email}
          onChange={handleChange("email")}
          autoComplete="email"
          errorMessage={errors.email}
        />

        <Input
          id="password"
          label="비밀번호"
          type="password"
          placeholder="비밀번호를 작성해주세요"
          value={formValues.password}
          onChange={handleChange("password")}
          autoComplete="current-password"
          errorMessage={errors.password}
        />

        {errors.submit ? <p className="footnote4 text-red-500">{errors.submit}</p> : null}
      </div>

      <div className="mt-auto pt-10 pb-6">
        <Button type="submit" disabled={loginMutation.isPending}>
          {loginMutation.isPending ? "로그인 중..." : "로그인"}
        </Button>
      </div>
    </form>
  );
};

export default LoginForm;

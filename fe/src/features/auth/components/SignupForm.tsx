import { type ChangeEvent, type JSX, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useSignup } from "@/features/auth/hooks/hook";
import Button from "@/shared/components/common/Button";
import Input from "@/shared/components/common/Input";
import { ApiError } from "@/shared/types/commonApiType";

interface SignupFormValues {
  email: string;
  password: string;
  name: string;
}

interface SignupFormErrors {
  email?: string;
  password?: string;
  name?: string;
  submit?: string;
}

const initialFormValues: SignupFormValues = {
  email: "",
  password: "",
  name: "",
};

const SignupForm = () => {
  const [formValues, setFormValues] = useState<SignupFormValues>(initialFormValues);
  const [errors, setErrors] = useState<SignupFormErrors>({});

  const signupMutation = useSignup();
  const navigate = useNavigate();

  const handleChange = (field: keyof SignupFormValues) => (e: ChangeEvent<HTMLInputElement>) => {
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

  const validateForm = () => {
    const nextErrors: SignupFormErrors = {};

    if (!formValues.email.trim()) {
      nextErrors.email = "이메일을 입력해주세요.";
    }

    if (!formValues.password.trim()) {
      nextErrors.password = "비밀번호를 입력해주세요.";
    }

    if (!formValues.name.trim()) {
      nextErrors.name = "이름을 입력해주세요.";
    }

    setErrors(nextErrors);

    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = (
    e: Parameters<NonNullable<JSX.IntrinsicElements["form"]["onSubmit"]>>[0]
  ) => {
    e.preventDefault();

    if (!validateForm()) {
      return;
    }

    signupMutation.mutate(formValues, {
      onSuccess: () => {
        setFormValues(initialFormValues);
        setErrors({});
        alert("회원가입이 완료되었습니다.");
        navigate("/login");
      },
      onError: (error) => {
        const errorMessage = error instanceof ApiError ? error.message : "회원가입에 실패했습니다.";

        setErrors((prev) => ({
          ...prev,
          submit: errorMessage,
        }));
      },
    });
  };

  return (
    <form onSubmit={handleSubmit} className="mt-16 flex flex-1 flex-col">
      <div className="flex flex-col gap-8 px-2.5">
        <Input
          id="email"
          label="이메일"
          type="email"
          placeholder="이메일을 작성해주세요"
          value={formValues.email}
          onChange={handleChange("email")}
          errorMessage={errors.email}
          autoComplete="email"
        />

        <Input
          id="password"
          label="비밀번호"
          type="password"
          placeholder="비밀번호를 작성해주세요"
          value={formValues.password}
          onChange={handleChange("password")}
          errorMessage={errors.password}
          autoComplete="new-password"
        />

        <Input
          id="name"
          label="이름"
          type="text"
          placeholder="이름을 작성해주세요"
          value={formValues.name}
          onChange={handleChange("name")}
          errorMessage={errors.name}
          autoComplete="name"
        />

        {errors.submit ? <p className="footnote4 text-red-500">{errors.submit}</p> : null}
      </div>

      <div className="mt-auto pt-10 pb-6">
        <Button type="submit" disabled={signupMutation.isPending}>
          {signupMutation.isPending ? "회원가입 중..." : "회원가입"}
        </Button>
      </div>
    </form>
  );
};

export default SignupForm;

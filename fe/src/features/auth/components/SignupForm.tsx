import { type CSSProperties, type JSX, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useSignup } from "@/features/auth/hooks/hook";
import Button from "@/shared/components/common/Button";
import FormField from "@/shared/components/common/FormField";
import Input from "@/shared/components/common/Input";
import { ApiError } from "@/shared/types/commonApiType";

interface SignupFormValues {
  email: string;
  password: string;
  nickname: string;
}

interface SignupFormErrors {
  email?: string;
  password?: string;
  nickname?: string;
  submit?: string;
}

const initialFormValues: SignupFormValues = {
  email: "",
  password: "",
  nickname: "",
};

const NICKNAME_MIN_LENGTH = 2;
const NICKNAME_MAX_LENGTH = 10;
const PASSWORD_MIN_LENGTH = 8;
const PASSWORD_MAX_LENGTH = 20;

const SignupForm = () => {
  const [formValues, setFormValues] = useState<SignupFormValues>(initialFormValues);
  const [errors, setErrors] = useState<SignupFormErrors>({});

  const signupMutation = useSignup();
  const navigate = useNavigate();

  const handleChange = (field: keyof SignupFormValues) => (value: string) => {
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
    } else if (
      formValues.password.length < PASSWORD_MIN_LENGTH ||
      formValues.password.length > PASSWORD_MAX_LENGTH
    ) {
      nextErrors.password = `비밀번호는 ${PASSWORD_MIN_LENGTH}자 이상 ${PASSWORD_MAX_LENGTH}자 이하여야 합니다.`;
    }

    if (!formValues.nickname.trim()) {
      nextErrors.nickname = "닉네임을 입력해주세요.";
    } else if (
      formValues.nickname.length < NICKNAME_MIN_LENGTH ||
      formValues.nickname.length > NICKNAME_MAX_LENGTH
    ) {
      nextErrors.nickname = `닉네임은 ${NICKNAME_MIN_LENGTH}자 이상 ${NICKNAME_MAX_LENGTH}자 이하여야 합니다.`;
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
        const errorMessage =
          error instanceof ApiError ? error.message : "회원가입 중 문제가 발생했습니다.";

        setErrors((prev) => ({
          ...prev,
          submit: errorMessage,
        }));
      },
    });
  };

  return (
    <form onSubmit={handleSubmit} className="flex flex-1 w-full flex-col gap-4 px-8!">
      <div className="flex flex-col gap-6">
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
            autoComplete="new-password"
            minLength={PASSWORD_MIN_LENGTH}
            maxLength={PASSWORD_MAX_LENGTH}
            error={!!errors.password}
          />
        </FormField>

        <FormField label="닉네임" required error={errors.nickname}>
          <Input
            id="nickname"
            type="text"
            placeholder="닉네임을 입력해주세요"
            value={formValues.nickname}
            onChange={handleChange("nickname")}
            autoComplete="nickname"
            minLength={NICKNAME_MIN_LENGTH}
            maxLength={NICKNAME_MAX_LENGTH}
            error={!!errors.nickname}
          />
        </FormField>

        {errors.submit ? <p className="footnote4 text-um-red">{errors.submit}</p> : null}
      </div>

      <div className="px-5 pt-8 pb-2 mt-auto">
        <Button
          type="submit"
          disabled={signupMutation.isPending}
          display="block"
          htmlStyle={
            {
              "--button-background-color": "var(--color-um-camel)",
              "--button-color": "#ffffff",
            } as CSSProperties
          }
          className="shadow-md transition-opacity hover:opacity-90"
        >
          {signupMutation.isPending ? "회원가입 중..." : "회원가입"}
        </Button>
      </div>
    </form>
  );
};

export default SignupForm;

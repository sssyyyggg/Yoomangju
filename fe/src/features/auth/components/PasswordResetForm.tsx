import { type CSSProperties, type JSX, useMemo, useState } from "react";

import { usePasswordReset, usePasswordResetRequest } from "@/features/auth/hooks";
import Button from "@/shared/components/common/Button";
import FormField from "@/shared/components/common/FormField";
import Input from "@/shared/components/common/Input";
import { ApiError } from "@/shared/types/commonApiType";
import { useNavigate } from "react-router-dom";

interface PasswordResetFormProps {
  initialEmail?: string;
  emailReadOnly?: boolean;
  onResetSuccess?: () => void;
}

interface PasswordResetFormValues {
  email: string;
  authCode: string;
  password: string;
}

interface PasswordResetFormErrors {
  email?: string;
  authCode?: string;
  password?: string;
  submit?: string;
}

const PASSWORD_MIN_LENGTH = 8;
const PASSWORD_MAX_LENGTH = 20;

const buttonStyle = {
  "--button-background-color": "var(--color-um-camel)",
  "--button-color": "#ffffff",
} as CSSProperties;

const PasswordResetForm = ({
  initialEmail = "",
  emailReadOnly = false,
  onResetSuccess,
}: PasswordResetFormProps) => {
  const [formValues, setFormValues] = useState<PasswordResetFormValues>({
    email: initialEmail,
    authCode: "",
    password: "",
  });
  const [errors, setErrors] = useState<PasswordResetFormErrors>({});
  const [notice, setNotice] = useState("");

  const requestMutation = usePasswordResetRequest();
  const resetMutation = usePasswordReset();

  const emailValue = emailReadOnly ? initialEmail : formValues.email;
  const isBusy = requestMutation.isPending || resetMutation.isPending;

  const canRequestCode = useMemo(
    () => !!emailValue.trim() && !requestMutation.isPending,
    [emailValue, requestMutation.isPending]
  );
  const navigate = useNavigate();

  const handleChange = (field: keyof PasswordResetFormValues) => (value: string) => {
    setFormValues((prev) => ({
      ...prev,
      [field]: value,
    }));
    setErrors((prev) => ({
      ...prev,
      [field]: "",
      submit: "",
    }));
    setNotice("");
  };

  const validateResetForm = () => {
    const nextErrors: PasswordResetFormErrors = {};

    if (!emailValue.trim()) {
      nextErrors.email = "이메일을 입력해주세요.";
    }

    if (!formValues.authCode.trim()) {
      nextErrors.authCode = "인증코드를 입력해주세요.";
    }

    if (!formValues.password.trim()) {
      nextErrors.password = "새 비밀번호를 입력해주세요.";
    } else if (
      formValues.password.length < PASSWORD_MIN_LENGTH ||
      formValues.password.length > PASSWORD_MAX_LENGTH
    ) {
      nextErrors.password = `비밀번호는 ${PASSWORD_MIN_LENGTH}자 이상 ${PASSWORD_MAX_LENGTH}자 이하로 입력해주세요.`;
    }

    setErrors(nextErrors);

    return Object.keys(nextErrors).length === 0;
  };

  const handleRequestCode = () => {
    if (!emailValue.trim()) {
      setErrors((prev) => ({
        ...prev,
        email: "이메일을 입력해주세요.",
      }));
      return;
    }

    requestMutation.mutate(
      { email: emailValue },
      {
        onSuccess: (response) => {
          setNotice(response.message || "인증코드가 이메일로 발송되었습니다.");
        },
        onError: (error) => {
          const message =
            error instanceof ApiError ? error.message : "인증코드 발급 중 오류가 발생했습니다.";
          setErrors((prev) => ({
            ...prev,
            submit: message,
          }));
        },
      }
    );
  };

  const handleSubmit = (
    e: Parameters<NonNullable<JSX.IntrinsicElements["form"]["onSubmit"]>>[0]
  ) => {
    e.preventDefault();

    if (!validateResetForm()) {
      return;
    }

    resetMutation.mutate(
      {
        email: emailValue,
        auth_code: formValues.authCode,
        new_password: formValues.password,
      },
      {
        onSuccess: (response) => {
          setFormValues({
            email: emailReadOnly ? initialEmail : "",
            authCode: "",
            password: "",
          });
          setErrors({});
          setNotice(response.message || "비밀번호가 변경되었습니다.");
          onResetSuccess?.();
          navigate("/");
        },
        onError: (error) => {
          const message =
            error instanceof ApiError ? error.message : "비밀번호 재설정 중 오류가 발생했습니다.";
          setErrors((prev) => ({
            ...prev,
            submit: message,
          }));
        },
      }
    );
  };

  return (
    <form onSubmit={handleSubmit} className="flex flex-1 flex-col w-full gap-4 px-8!">
      <div className="flex flex-col gap-6">
        <FormField label="이메일" required error={errors.email}>
          <div className="flex gap-2">
            <div className="min-w-0 flex-1">
              <Input
                id="password-reset-email"
                type="email"
                placeholder="이메일을 입력해주세요"
                value={emailValue}
                onChange={handleChange("email")}
                autoComplete="email"
                readOnly={emailReadOnly}
                error={!!errors.email}
              />
            </div>
            <button
              type="button"
              onClick={handleRequestCode}
              disabled={!canRequestCode}
              className="h-9.75 shrink-0 rounded-[10px] bg-um-camel px-3 text-[13px] font-bold text-white disabled:cursor-default disabled:opacity-60"
            >
              {requestMutation.isPending ? "발급 중" : "인증코드 발급"}
            </button>
          </div>
        </FormField>

        <FormField label="인증코드" required error={errors.authCode}>
          <Input
            id="password-reset-auth-code"
            type="text"
            placeholder="인증코드를 입력해주세요"
            value={formValues.authCode}
            onChange={handleChange("authCode")}
            autoComplete="one-time-code"
            error={!!errors.authCode}
          />
        </FormField>

        <FormField label="새 비밀번호" required error={errors.password}>
          <Input
            id="password-reset-password"
            type="password"
            placeholder="새 비밀번호를 입력해주세요"
            value={formValues.password}
            onChange={handleChange("password")}
            autoComplete="new-password"
            minLength={PASSWORD_MIN_LENGTH}
            maxLength={PASSWORD_MAX_LENGTH}
            error={!!errors.password}
          />
        </FormField>
      </div>

      {notice ? <p className="footnote4 text-[#2ba61e]">{notice}</p> : null}
      {errors.submit ? <p className="footnote4 text-um-red">{errors.submit}</p> : null}

      <div className="px-5 pt-8 pb-2 mt-auto">
        <Button
          type="submit"
          disabled={isBusy}
          display="block"
          htmlStyle={buttonStyle}
          className="shadow-md transition-opacity hover:opacity-90"
        >
          {resetMutation.isPending ? "변경 중..." : "비밀번호 변경"}
        </Button>
      </div>
    </form>
  );
};

export default PasswordResetForm;

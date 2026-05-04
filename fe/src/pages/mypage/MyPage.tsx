import { type CSSProperties, type JSX, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import PasswordResetForm from "@/features/auth/components/PasswordResetForm";
import { useAuthUser, useUpdateMyInfo } from "@/features/auth/hooks";
import AppHeader from "@/shared/components/layout/AppHeader";
import Button from "@/shared/components/common/Button";
import FormField from "@/shared/components/common/FormField";
import Input from "@/shared/components/common/Input";
import { ApiError } from "@/shared/types/commonApiType";

interface NicknameErrors {
  nickname?: string;
  submit?: string;
}

const buttonStyle = {
  "--button-background-color": "var(--color-um-camel)",
  "--button-color": "#ffffff",
} as CSSProperties;

const MyPage = () => {
  const navigate = useNavigate();
  const { data: user, isLoading, isError, error } = useAuthUser();
  const updateMyInfoMutation = useUpdateMyInfo();
  const [nickname, setNickname] = useState("");
  const [errors, setErrors] = useState<NicknameErrors>({});
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (user) {
      setNickname(user.nickname);
    }
  }, [user]);

  useEffect(() => {
    if (isError) {
      const status = error instanceof ApiError ? error.status : undefined;

      if (status === 401 || status === 403) {
        navigate("/login");
      }
    }
  }, [error, isError, navigate]);

  const handleNicknameChange = (value: string) => {
    setNickname(value);
    setErrors({});
    setNotice("");
  };

  const handleNicknameSubmit = (
    e: Parameters<NonNullable<JSX.IntrinsicElements["form"]["onSubmit"]>>[0]
  ) => {
    e.preventDefault();

    const trimmedNickname = nickname.trim();

    if (!trimmedNickname) {
      setErrors({
        nickname: "닉네임을 입력해주세요.",
      });
      return;
    }

    updateMyInfoMutation.mutate(
      { nickname: trimmedNickname },
      {
        onSuccess: (updatedUser) => {
          setNickname(updatedUser.nickname);
          setErrors({});
          setNotice("닉네임이 수정되었습니다.");
        },
        onError: (mutationError) => {
          const message =
            mutationError instanceof ApiError
              ? mutationError.message
              : "닉네임 수정 중 오류가 발생했습니다.";

          setErrors((prev) => ({
            ...prev,
            submit: message,
          }));
        },
      }
    );
  };

  return (
    <>
      <AppHeader />
      <main className="min-h-[calc(100dvh-64px)] bg-um-bggray px-5 py-10">
        <section className="mx-auto flex w-full max-w-[960px] flex-col gap-6">
          <header className="flex flex-col gap-2">
            <h1 className="title1 text-um-txtblack">마이페이지</h1>
            <p className="body4 text-[#6b5a47]">내 정보와 계정 보안을 관리합니다.</p>
          </header>

          {isLoading ? (
            <div className="rounded-2xl border border-um-linen bg-white/70 p-8 text-center text-[#6b5a47] shadow-card">
              회원 정보를 불러오는 중입니다.
            </div>
          ) : null}

          {isError ? (
            <div className="rounded-2xl border border-um-linen bg-white/70 p-8 text-center text-um-red shadow-card">
              {error instanceof ApiError ? error.message : "회원 정보를 불러오지 못했습니다."}
            </div>
          ) : null}

          {user ? (
            <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
              <section className="rounded-2xl border border-um-linen bg-white/70 p-6 shadow-card">
                <div className="mb-6 flex flex-col gap-1">
                  <h2 className="title5 text-um-txtblack">회원 정보</h2>
                  <p className="footnote2 text-[#8c7762]">{user.email}</p>
                </div>

                <dl className="mb-6 grid gap-3 rounded-xl bg-[#fffdf9] p-4 text-sm">
                  <div className="flex items-center justify-between gap-4">
                    <dt className="font-semibold text-[#8c7762]">레벨</dt>
                    <dd className="font-bold text-[#3d2c1e]">{user.levelName}</dd>
                  </div>
                  <div className="flex items-center justify-between gap-4">
                    <dt className="font-semibold text-[#8c7762]">현재 경험치</dt>
                    <dd className="font-bold text-[#3d2c1e]">{user.currentExp}</dd>
                  </div>
                  <div className="flex items-center justify-between gap-4">
                    <dt className="font-semibold text-[#8c7762]">최근 기록 ID</dt>
                    <dd className="font-bold text-[#3d2c1e]">{user.lastLogId ?? "-"}</dd>
                  </div>
                </dl>

                <form onSubmit={handleNicknameSubmit} className="flex flex-col gap-4">
                  <FormField label="닉네임" required error={errors.nickname}>
                    <Input
                      id="mypage-nickname"
                      type="text"
                      placeholder="닉네임을 입력해주세요"
                      value={nickname}
                      onChange={handleNicknameChange}
                      autoComplete="nickname"
                      error={!!errors.nickname}
                    />
                  </FormField>

                  {notice ? <p className="footnote4 text-um-hvblue">{notice}</p> : null}
                  {errors.submit ? <p className="footnote4 text-um-red">{errors.submit}</p> : null}

                  <Button
                    type="submit"
                    disabled={updateMyInfoMutation.isPending}
                    display="block"
                    htmlStyle={buttonStyle}
                    className="shadow-md transition-opacity hover:opacity-90"
                  >
                    {updateMyInfoMutation.isPending ? "수정 중..." : "닉네임 수정"}
                  </Button>
                </form>
              </section>

              <section className="rounded-2xl border border-um-linen bg-white/70 p-6 shadow-card">
                <div className="mb-6 flex flex-col gap-1">
                  <h2 className="title5 text-um-txtblack">비밀번호 변경</h2>
                  <p className="footnote2 text-[#8c7762]">
                    이메일 인증코드로 새 비밀번호를 설정합니다.
                  </p>
                </div>

                <PasswordResetForm initialEmail={user.email} emailReadOnly />
              </section>
            </div>
          ) : null}
        </section>
      </main>
    </>
  );
};

export default MyPage;

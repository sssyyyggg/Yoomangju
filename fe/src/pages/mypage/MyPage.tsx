import { type CSSProperties, type JSX, useState } from "react";

import PasswordResetForm from "@/features/auth/components/PasswordResetForm";
import { useAuthUser, useUpdateMyInfo } from "@/features/auth/hooks";
import type { UserInfo } from "@/features/auth/types";
import {
  getLevelProgressPercent,
  getNextUserLevelMeta,
  getUserLevelMeta,
} from "@/features/auth/types/levelMapping";
import Button from "@/shared/components/common/Button";
import FormField from "@/shared/components/common/FormField";
import Input from "@/shared/components/common/Input";
import AppHeader from "@/shared/components/layout/AppHeader";
import { ApiError } from "@/shared/types/commonApiType";

interface NicknameErrors {
  nickname?: string;
  submit?: string;
}

interface NicknameFormProps {
  initialNickname: string;
}

const NICKNAME_MAX_LENGTH = 20;

const buttonStyle = {
  "--button-background-color": "var(--color-um-camel)",
  "--button-color": "#ffffff",
} as CSSProperties;

const NicknameForm = ({ initialNickname }: NicknameFormProps) => {
  const updateMyInfoMutation = useUpdateMyInfo();
  const [nickname, setNickname] = useState(initialNickname);
  const [errors, setErrors] = useState<NicknameErrors>({});
  const [notice, setNotice] = useState("");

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

    if (trimmedNickname.length > NICKNAME_MAX_LENGTH) {
      setErrors({
        nickname: `닉네임은 ${NICKNAME_MAX_LENGTH}자 이내로 입력해주세요.`,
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
              : "닉네임 수정 중 문제가 발생했습니다.";

          setErrors((prev) => ({
            ...prev,
            submit: message,
          }));
        },
      }
    );
  };

  const trimmedNicknameLength = nickname.trim().length;

  return (
    <form onSubmit={handleNicknameSubmit} className="flex flex-1 flex-col w-full gap-4 px-8!">
      <FormField label="닉네임" required error={errors.nickname}>
        <div className="relative">
          <Input
            id="mypage-nickname"
            type="text"
            placeholder="닉네임을 입력해주세요"
            value={nickname}
            onChange={handleNicknameChange}
            autoComplete="nickname"
            maxLength={NICKNAME_MAX_LENGTH}
            error={!!errors.nickname}
            rightPadding="54px"
          />
          <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[11px] font-semibold text-[#b19a84]">
            {trimmedNicknameLength}/{NICKNAME_MAX_LENGTH}
          </span>
        </div>
      </FormField>

      {notice ? <p className="footnote4 text-[#2ba61e]">{notice}</p> : null}
      {errors.submit ? <p className="footnote4 text-um-red">{errors.submit}</p> : null}

      <div className="px-5 pt-8 pb-2 mt-auto">
        <Button
          type="submit"
          disabled={updateMyInfoMutation.isPending}
          display="block"
          htmlStyle={buttonStyle}
          className="shadow-md transition-opacity hover:opacity-90"
        >
          {updateMyInfoMutation.isPending ? "수정 중..." : "닉네임 수정"}
        </Button>
      </div>
    </form>
  );
};

const UserInfoCard = ({ user }: { user: UserInfo }) => {
  const levelMeta = getUserLevelMeta(user.levelName);
  const nextLevelMeta = getNextUserLevelMeta(user.levelName);
  const progressPercent = getLevelProgressPercent(user.levelName, user.currentExp);
  const currentLevelExp = levelMeta.requiredExp;
  const targetExp = nextLevelMeta?.requiredExp ?? levelMeta.requiredExp;
  const currentStepExp = Math.max(0, user.currentExp - currentLevelExp);
  const targetStepExp = Math.max(0, targetExp - currentLevelExp);

  return (
    <section className="flex h-full min-h-[520px] flex-col rounded-2xl border border-um-linen bg-white/70 p-6 shadow-card">
      <div className="mb-6 flex flex-col gap-1">
        <h2 className="title5 text-um-txtblack">사용자 정보</h2>
        <p className="footnote2 text-[#8c7762]">{user.email}</p>
      </div>

      <div className="mb-6 rounded-2xl border border-[#f0dfc8] bg-[#fffdf9] p-5">
        <div className="flex items-center gap-5">
          <div className="grid size-28 shrink-0 place-items-center overflow-hidden rounded-2xl bg-[#f7efe5]">
            <img
              src={levelMeta.image}
              alt={user.levelName}
              className="h-full w-full object-contain"
            />
          </div>

          <div className="min-w-0 flex-1">
            <p className="footnote2 mb-1 text-[#8c7762]">현재 레벨</p>
            <h3 className="title5 text-um-txtblack">{user.levelName}</h3>
            <p className="footnote3 mt-2 text-[#8c7762]">
              {nextLevelMeta
                ? `${currentStepExp.toLocaleString()} / ${targetStepExp.toLocaleString()} EXP`
                : `${user.currentExp.toLocaleString()} EXP`}
            </p>
          </div>
        </div>

        <div className="mt-5">
          <div className="mb-2 flex items-center justify-between text-[12px] font-semibold text-[#8c7762]">
            <span>{nextLevelMeta ? `다음 레벨: ${nextLevelMeta.levelName}` : "최고 레벨 달성"}</span>
            <span>{Math.round(progressPercent)}%</span>
          </div>
          <div className="h-3 overflow-hidden rounded-full bg-[#eadcc9]">
            <div
              className="h-full rounded-full bg-um-camel transition-[width] duration-300"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>
      </div>

      <NicknameForm initialNickname={user.nickname} />
    </section>
  );
};

const PasswordSection = ({ email }: { email: string }) => {
  return (
    <section className="flex h-full min-h-[520px] flex-col rounded-2xl border border-um-linen bg-white/70 p-6 shadow-card">
      <div className="mb-6 flex flex-col gap-1">
        <h2 className="title5 text-um-txtblack">비밀번호 변경</h2>
        <p className="footnote2 text-[#8c7762]">
          이메일 인증 후 새 비밀번호로 변경할 수 있습니다.
        </p>
      </div>

      <PasswordResetForm initialEmail={email} emailReadOnly />
    </section>
  );
};

const MyPage = () => {
  const { data: user, isLoading, isError, error } = useAuthUser();

  return (
    <>
      <AppHeader />
      <main className="min-h-[calc(100dvh-64px)] bg-um-bggray px-5 py-10">
        <section className="mx-auto flex w-full max-w-240 flex-col gap-6">
          <header className="flex flex-col gap-2">
            <h1 className="title1 text-um-txtblack">마이페이지</h1>
            <p className="body4 text-[#6b5a47]">
              내 정보와 보안 설정을 관리할 수 있습니다.
            </p>
          </header>

          {isLoading ? (
            <div className="rounded-2xl border border-um-linen bg-white/70 p-8 text-center text-[#6b5a47] shadow-card">
              사용자 정보를 불러오는 중입니다.
            </div>
          ) : null}

          {isError ? (
            <div className="rounded-2xl border border-um-linen bg-white/70 p-8 text-center text-um-red shadow-card">
              {error instanceof ApiError ? error.message : "사용자 정보를 불러오지 못했습니다."}
            </div>
          ) : null}

          {user ? (
            <div className="grid items-stretch gap-6 lg:grid-cols-[1fr_1fr]">
              <UserInfoCard user={user} />
              <PasswordSection email={user.email} />
            </div>
          ) : null}
        </section>
      </main>
    </>
  );
};

export default MyPage;

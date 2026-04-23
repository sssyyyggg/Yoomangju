import { useState } from "react";
import type { InputHTMLAttributes } from "react";

import EyeClosed from "@/features/assets/icon/eye-close-line.svg";
import EyeOpen from "@/features/assets/icon/eye-line.svg";

type InputProps = {
  label?: string;
  errorMessage?: string;
  wrapperClassName?: string;
  inputClassName?: string;
} & InputHTMLAttributes<HTMLInputElement>;

const Input = ({
  label,
  errorMessage,
  wrapperClassName = "",
  inputClassName = "",
  type = "text",
  id,
  ...props
}: InputProps) => {
  const [isPasswordVisible, setIsPasswordVisible] = useState(false);

  const isPasswordType = type === "password";
  const currentType = isPasswordType ? (isPasswordVisible ? "text" : "password") : type;

  return (
    <div className={`w-full ${wrapperClassName}`}>
      {label ? (
        <label htmlFor={id} className="body3 text-wt-txtblack mb-2 block">
          {label}
        </label>
      ) : null}

      <div
        className={`focus-within:border-wt-txtblack border-wt-txtgray flex items-center border-b-2 transition-colors duration-200`}
      >
        <input
          id={id}
          type={currentType}
          className={`body4 text-wt-txtblack placeholder:text-wt-txtlightgray w-full bg-transparent px-0 py-2 outline-none disabled:cursor-not-allowed disabled:opacity-50 ${inputClassName} `}
          {...props}
        />

        {isPasswordType ? (
          <button
            type="button"
            onClick={() => setIsPasswordVisible((prev) => !prev)}
            className="ml-2 shrink-0 py-2"
          >
            {isPasswordVisible ? (
              <img src={EyeOpen} alt="보기" className="h-5 w-5" />
            ) : (
              <img src={EyeClosed} alt="숨김" className="h-5 w-5" />
            )}
          </button>
        ) : null}
      </div>

      {errorMessage ? <p className="footnote4 mt-2 text-red-500">{errorMessage}</p> : null}
    </div>
  );
};

export default Input;

import React from "react";
import type { InputProps } from "./types";

export const Input: React.FC<InputProps> = ({
  id,
  name,
  placeholder,
  value,
  onChange,
  onFocus,
  onBlur,
  type = "text",
  error,
  icon,
  autoComplete,
  disabled,
  readOnly,
}) => (
  <div style={{ position: "relative" }}>
    {icon && (
      <span
        style={{
          position: "absolute",
          left: "12px",
          top: "50%",
          transform: "translateY(-50%)",
          fontSize: "14px",
          pointerEvents: "none",
        }}
      >
        {icon}
      </span>
    )}
    <input
      id={id}
      name={name}
      type={type}
      placeholder={placeholder}
      value={value}
      autoComplete={autoComplete}
      disabled={disabled}
      readOnly={readOnly}
      style={{
        width: "100%",
        padding: icon ? "10px 14px 10px 34px" : "10px 14px",
        border: `1px solid ${error ? "#c0392b" : "#f0dfc8"}`,
        borderRadius: "10px",
        background: "#fff",
        fontSize: "13px",
        color: "#3a2010",
        outline: "none",
        fontFamily: "inherit",
        boxSizing: "border-box",
        transition: "border-color 0.15s, box-shadow 0.15s",
      }}
      onChange={(e) => onChange(e.target.value)}
      onFocus={(e) => {
        e.currentTarget.style.borderColor = "#C4956A";
        e.currentTarget.style.boxShadow = "0 0 0 3px rgba(196,149,106,0.15)";
        onFocus?.(e);
      }}
      onBlur={(e) => {
        e.currentTarget.style.borderColor = error ? "#c0392b" : "#f0dfc8";
        e.currentTarget.style.boxShadow = "none";
        onBlur?.(e);
      }}
    />
  </div>
);

export default Input;

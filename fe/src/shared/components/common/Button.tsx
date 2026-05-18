import React, { type ElementType, type CSSProperties } from "react";
import { adaptive, colors } from "@/shared/styles/colors";
import type { ButtonProps } from "./types";

const sizeStyles: Record<string, CSSProperties> = {
  small: { padding: "0 12px", height: "32px", fontSize: "14px", borderRadius: "6px" },
  medium: { padding: "0 16px", height: "40px", fontSize: "15px", borderRadius: "8px" },
  large: { padding: "0 20px", height: "48px", fontSize: "16px", borderRadius: "12px" },
  xlarge: { padding: "0 24px", height: "56px", fontSize: "17px", borderRadius: "16px" },
};

const displayStyles: Record<string, React.CSSProperties> = {
  inline: { display: "inline-flex", width: "auto" },
  block: { display: "flex", width: "100%" },
  full: { display: "flex", width: "100%", borderRadius: "0" },
};

export const Button = React.forwardRef<HTMLElement, ButtonProps>(
  (
    {
      as = "button",
      color = "primary",
      variant = "fill",
      display = "inline",
      size = "large",
      loading = false,
      disabled = false,
      type = "button",
      htmlStyle,
      children,
      className,
      "aria-label": ariaLabel,
      href,
      ...rest
    },
    ref
  ) => {
    const Component = as as ElementType;

    const getThemeStyles = (): React.CSSProperties => {
      let baseStyle: React.CSSProperties = {};

      if (variant === "fill") {
        switch (color) {
          case "primary":
            baseStyle = {
              "--button-background-color": colors.blue500,
              "--button-color": colors.white,
            } as React.CSSProperties;
            break;
          case "danger":
            baseStyle = {
              "--button-background-color": colors.red500,
              "--button-color": colors.white,
            } as React.CSSProperties;
            break;
          case "dark":
            baseStyle = {
              "--button-background-color": adaptive.grey700,
              "--button-color": colors.white,
            } as React.CSSProperties;
            break;
          case "light":
            baseStyle = {
              "--button-background-color": colors.white,
              "--button-color": adaptive.grey600,
            } as React.CSSProperties;
            break;
        }
      } else if (variant === "weak") {
        switch (color) {
          case "primary":
            baseStyle = {
              "--button-background-color": colors.blue100,
              "--button-color": colors.blue600,
            } as React.CSSProperties;
            break;
          case "danger":
            baseStyle = {
              "--button-background-color": colors.red100,
              "--button-color": colors.red600,
            } as React.CSSProperties;
            break;
          case "dark":
            baseStyle = {
              "--button-background-color": adaptive.grey100,
              "--button-color": adaptive.grey600,
            } as React.CSSProperties;
            break;
          case "light":
            baseStyle = {
              "--button-background-color": "rgba(255, 255, 255, 0.15)",
              "--button-color": colors.white,
            } as React.CSSProperties;
            break;
        }
      }
      return baseStyle;
    };

    const isInteractionDisabled = disabled || loading;

    const combinedStyle: React.CSSProperties = {
      ...displayStyles[display],
      ...sizeStyles[size],
      ...getThemeStyles(),
      alignItems: "center",
      justifyContent: "center",
      border: "none",
      cursor: isInteractionDisabled ? "not-allowed" : "pointer",
      fontWeight: 600,
      textDecoration: "none",
      position: "relative",
      overflow: "hidden",
      transition: "background-color 0.2s ease, opacity 0.2s ease",

      backgroundColor: "var(--button-background-color)",
      color: "var(--button-color)",
      opacity: isInteractionDisabled ? "var(--button-disabled-opacity-color, 0.5)" : 1,
      ...htmlStyle,
    };

    const accessibilityProps = {
      "aria-disabled": isInteractionDisabled,
      "aria-busy": loading,

      "aria-label": loading && !ariaLabel ? "처리 중" : ariaLabel,
    };

    return (
      <Component
        ref={ref}
        type={as === "button" ? type : undefined}
        href={as === "a" ? href : undefined}
        disabled={as === "button" ? isInteractionDisabled : undefined}
        style={combinedStyle}
        className={className}
        onClick={isInteractionDisabled ? undefined : rest.onClick}
        {...accessibilityProps}
        {...rest}
      >
        <span
          style={{ opacity: loading ? 0 : 1, display: "flex", alignItems: "center", gap: "8px" }}
        >
          {children}
        </span>

        {loading && (
          <span
            style={{
              position: "absolute",
              left: "50%",
              top: "50%",
              transform: "translate(-50%, -50%)",
              display: "flex",
              gap: "4px",
            }}
            aria-hidden="true"
          >
            {[0, 1, 2].map((i) => (
              <span
                key={i}
                style={{
                  width: "6px",
                  height: "6px",
                  backgroundColor: "currentColor",
                  borderRadius: "50%",
                  opacity: 0.6,
                }}
              />
            ))}
          </span>
        )}
      </Component>
    );
  }
);

Button.displayName = "Button";
export default Button;

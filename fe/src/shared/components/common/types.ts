import React, {
  type ReactNode,
  type CSSProperties,
  type ButtonHTMLAttributes,
  type AnchorHTMLAttributes,
} from "react";

export type BadgeSize = "xsmall" | "small" | "medium" | "large";
export type BadgeColor = "blue" | "red" | "grey" | "green";
export type BadgeVariant = "fill" | "outline";

export interface BadgeProps {
  size?: BadgeSize;
  color?: BadgeColor;
  variant?: BadgeVariant;
  children: ReactNode;
  className?: string;
  fullWidth?: boolean;
  maxLength?: number;
}

export interface BaseButtonProps {
  as?: "button" | "a";
  color?: "primary" | "danger" | "light" | "dark";
  variant?: "fill" | "weak";
  display?: "inline" | "block" | "full";
  size?: "small" | "medium" | "large" | "xlarge";
  loading?: boolean;
  disabled?: boolean;
  htmlStyle?: CSSProperties;
  children?: ReactNode;
}

export type ButtonProps = BaseButtonProps &
  Omit<ButtonHTMLAttributes<HTMLButtonElement>, keyof BaseButtonProps> &
  Omit<AnchorHTMLAttributes<HTMLAnchorElement>, keyof BaseButtonProps>;

export type SpacingSize = "none" | "xsmall" | "small" | "medium" | "large" | "xlarge";
export type RadiusSize = "none" | "small" | "medium" | "large" | "circle";
export type BoxBackground = "white" | "grey" | "transparent";
export type FlexAlign =
  | "flex-start"
  | "center"
  | "flex-end"
  | "space-between"
  | "space-around"
  | "stretch";

export interface BoxProps {
  children?: ReactNode;
  padding?: SpacingSize;
  paddingVertical?: SpacingSize;
  paddingHorizontal?: SpacingSize;
  margin?: SpacingSize;
  marginVertical?: SpacingSize;
  marginHorizontal?: SpacingSize;
  background?: BoxBackground;
  withBorder?: boolean;
  radius?: RadiusSize;
  direction?: "row" | "column";
  alignItems?: FlexAlign;
  justifyContent?: FlexAlign;
  wrap?: boolean;
  gap?: SpacingSize;
  fullWidth?: boolean;
  htmlStyle?: CSSProperties;
  className?: string;
  onClick?: React.MouseEventHandler<HTMLDivElement>;
  role?: React.AriaRole;
  "aria-label"?: string;
}

export type CardElevation = "none" | "low" | "medium" | "high";

export interface CardProps extends Omit<BoxProps, "withBorder"> {
  elevation?: CardElevation;
  clickable?: boolean;
  withBorder?: boolean;
}

export interface CardHeaderProps {
  title: ReactNode;
  right?: ReactNode;
  htmlStyle?: CSSProperties;
  className?: string;
}

export interface CardMediaProps {
  src?: string;
  alt?: string;
  height?: string;
  children?: ReactNode;
  htmlStyle?: CSSProperties;
  className?: string;
}

export interface CardFooterProps {
  children: ReactNode;
  htmlStyle?: CSSProperties;
  className?: string;
}

export interface SelectOption {
  label: string;
  value: string;
  disabled?: boolean;
}

export type SelectSize = "small" | "medium" | "large";

export interface SelectProps {
  options: SelectOption[];
  value?: string;
  defaultValue?: string;
  placeholder?: string;
  onChange?: (value: string) => void;
  size?: SelectSize;
  fullWidth?: boolean;
  disabled?: boolean;
  htmlStyle?: CSSProperties;
  className?: string;
}

export interface InputProps {
  id?: string;
  name?: string;
  label?: string;
  placeholder?: string;
  value?: string;
  onChange: (value: string) => void;
  onFocus?: () => void;
  onBlur?: () => void;
  onKeyDown?: (e: React.KeyboardEvent<HTMLInputElement>) => void;
  onEnter?: () => void;
  type?: string;
  error?: string | boolean;
  errorMessage?: string;
  icon?: ReactNode;
  autoComplete?: string;
  minLength?: number;
  maxLength?: number;
  disabled?: boolean;
  readOnly?: boolean;
  rightPadding?: string;
}

export interface FormFieldProps {
  label: string;
  required?: boolean;
  error?: string | boolean;
  children: ReactNode;
}

export interface TabProps {
  children: ReactNode;
  onChange: (index: number, key?: string | number) => void;
  size?: "large" | "small";
  fluid?: boolean;
  itemGap?: number;
  ariaLabel?: string;
}

export interface TabItemProps {
  children: ReactNode;
  selected: boolean;
  redBean?: boolean;
  onClick?: () => void;
}

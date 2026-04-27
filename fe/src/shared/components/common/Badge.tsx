import React from 'react';
import type { BadgeSize, BadgeColor, BadgeProps } from './types';

const colorMap: Record<BadgeColor, { bg: string; text: string }> = {
  blue: { bg: '#eef2ff', text: '#4338ca' },
  red: { bg: '#fef2f2', text: '#b91c1c' },
  grey: { bg: '#f3f4f6', text: '#4b5563' },
  green: { bg: '#f0fdf4', text: '#15803d' },
};

const sizeMap: Record<BadgeSize, { fontSize: string; padding: string }> = {
  xsmall: { fontSize: '10px', padding: '2px 8px' },
  small: { fontSize: '12px', padding: '4px 12px' },
  medium: { fontSize: '13px', padding: '5px 14px' },
  large: { fontSize: '14px', padding: '6px 16px' },
};

export const Badge: React.FC<BadgeProps> = ({
  size = 'medium',
  color = 'blue',
  variant = 'fill',
  children,
  className = '',
  fullWidth = false,
  maxLength = 10,
}) => {
  const styles = colorMap[color];
  const sizeStyles = sizeMap[size];

  const displayChildren =
    typeof children === 'string' && children.length > maxLength
      ? `${children.substring(0, maxLength)}...`
      : children;

  return (
    <span
      className={className}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        borderRadius: '6px',
        fontWeight: 600,
        whiteSpace: 'nowrap',
        transition: 'all 0.2s ease',
        width: fullWidth ? '100%' : 'fit-content',
        fontSize: sizeStyles.fontSize,
        padding: sizeStyles.padding,
        backgroundColor: variant === 'fill' ? styles.bg : 'transparent',
        color: styles.text,
        border: variant === 'outline' ? `1px solid ${styles.bg}` : 'none',
        letterSpacing: '-0.02em',
      }}
    >
      {displayChildren}
    </span>
  );
};

export default Badge;
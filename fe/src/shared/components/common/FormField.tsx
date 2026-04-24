import React from 'react';
import type { FormFieldProps } from './types';

export const FormField: React.FC<FormFieldProps> = ({ label, required, error, children }) => (
  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
    <label style={{ fontSize: '12px', fontWeight: 700, color: '#5c3d1e', letterSpacing: '-0.01em' }}>
      {label}
      {required && <span style={{ color: '#C4956A', marginLeft: '3px' }}>*</span>}
    </label>
    {children}
    {error && (
      <span style={{ fontSize: '11px', color: '#c0392b' }}>⚠ {error}</span>
    )}
  </div>
);

export default FormField;
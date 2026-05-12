import React from 'react';
import type { FormFieldProps } from './types';

export const FormField: React.FC<FormFieldProps> = ({ label, required, error, children }) => (
  <div className="flex flex-col gap-[6px]">
    <label className="text-[12px] font-bold text-[#5c3d1e] tracking-[-0.01em]">
      {label}
      {required && <span className="text-[#C4956A] ml-[3px]">*</span>}
    </label>
    {children}
    {error && (
      <span className="text-[11px] text-[#c0392b]">⚠ {error}</span>
    )}
  </div>
);

export default FormField;
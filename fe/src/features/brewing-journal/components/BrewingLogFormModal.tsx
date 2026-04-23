import React, { useState, useEffect } from 'react';
import type { BrewingLogEntry } from '../types';
import { Button, Input, FormField } from '@/shared/components/common';

// ────────────────────────────────────────────────────────────────
// BrewingLogFormModal - 양조 기록 추가/편집 공용 모달
// mode === 'create' → 빈 폼  /  mode === 'edit' → 기존 값 채움
// ────────────────────────────────────────────────────────────────

interface BrewingLogFormModalProps {
  mode: 'create' | 'edit';
  initialData?: BrewingLogEntry | null;
  onClose: () => void;
  onSubmit: (log: Omit<BrewingLogEntry, 'id'>) => void;
}

const todayStr = () => new Date().toISOString().slice(0, 10);

const BrewingLogFormModal: React.FC<BrewingLogFormModalProps> = ({
  mode,
  initialData,
  onClose,
  onSubmit,
}) => {
  const [title, setTitle] = useState('');
  const [date, setDate] = useState(todayStr());
  const [content, setContent] = useState('');
  const [errors, setErrors] = useState<{ title?: string; content?: string }>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  // 편집 모드일 때 기존 값으로 초기화
  useEffect(() => {
    if (mode === 'edit' && initialData) {
      setTitle(initialData.title);
      setDate(initialData.date);
      setContent(initialData.content);
    }
  }, [mode, initialData]);

  const validate = () => {
    const e: { title?: string; content?: string } = {};
    if (!title.trim()) e.title = '제목을 입력해주세요.';
    if (!content.trim()) e.content = '내용을 입력해주세요.';
    return e;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const e2 = validate();
    if (Object.keys(e2).length > 0) { setErrors(e2); return; }

    setIsSubmitting(true);
    onSubmit({ title: title.trim(), date, content: content.trim(), author: '나' });
    setIsSubmitting(false);
  };

  return (
    <>
      <style>{`
        @keyframes logModalIn {
          from { opacity: 0; transform: scale(0.96) translateY(8px); }
          to   { opacity: 1; transform: scale(1) translateY(0);      }
        }
      `}</style>

      {/* 오버레이 */}
      <div
        role="dialog"
        aria-modal="true"
        aria-label={mode === 'create' ? '양조 기록 추가' : '양조 기록 편집'}
        onClick={onClose}
        style={{
          position: 'fixed', inset: 0,
          background: 'rgba(20, 10, 0, 0.50)',
          backdropFilter: 'blur(4px)',
          zIndex: 1100,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          padding: '20px',
        }}
      >
        {/* 패널 */}
        <div
          onClick={(e) => e.stopPropagation()}
          style={{
            background: 'linear-gradient(160deg, #fffdf8 0%, #fdf6ea 100%)',
            borderRadius: '20px',
            width: '100%',
            maxWidth: '460px',
            boxShadow: '0 20px 60px rgba(80, 40, 10, 0.22)',
            border: '1px solid #f0dfc8',
            animation: 'logModalIn 0.22s ease',
            overflow: 'hidden',
          }}
        >
          {/* 모달 헤더 */}
          <div
            style={{
              padding: '20px 24px 16px',
              borderBottom: '1px solid #f0e4cc',
              display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '18px' }}>{mode === 'create' ? '✍️' : '📝'}</span>
              <span style={{ fontSize: '16px', fontWeight: 700, color: '#3a2010', letterSpacing: '-0.03em' }}>
                {mode === 'create' ? '새 양조 기록 추가' : '양조 기록 편집'}
              </span>
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label="모달 닫기"
              style={{
                background: 'none', border: 'none', cursor: 'pointer',
                color: '#9a8070', fontSize: '20px', padding: '2px 6px',
                borderRadius: '6px', lineHeight: 1,
              }}
            >
              ✕
            </button>
          </div>

          {/* 폼 */}
          <form onSubmit={handleSubmit} style={{ padding: '20px 24px 24px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
            {/* 제목 */}
            <FormField label="기록 제목" required error={errors.title}>
              <Input
                placeholder="예) 중간 점검, 덧술 추가, 담금 시작..."
                value={title}
                onChange={setTitle}
                error={!!errors.title}
              />
            </FormField>

            {/* 날짜 */}
            <FormField label="기록 날짜" required>
              <Input
                type="date"
                value={date}
                onChange={setDate}
              />
            </FormField>

            {/* 내용 */}
            <FormField label="내용" required error={errors.content}>
              <div style={{ position: 'relative' }}>
                <textarea
                  placeholder="오늘의 양조 상태를 자유롭게 기록해보세요..."
                  value={content}
                  onChange={(e) => {
                    setContent(e.target.value);
                    if (errors.content) setErrors((p) => ({ ...p, content: undefined }));
                  }}
                  rows={4}
                  style={{
                    width: '100%',
                    padding: '10px 14px',
                    border: `1px solid ${errors.content ? '#c0392b' : '#f0dfc8'}`,
                    borderRadius: '10px',
                    background: '#fff',
                    fontSize: '13px',
                    color: '#3a2010',
                    outline: 'none',
                    fontFamily: 'inherit',
                    boxSizing: 'border-box',
                    resize: 'vertical',
                    lineHeight: 1.65,
                    transition: 'border-color 0.15s, box-shadow 0.15s',
                  }}
                  onFocus={(e) => {
                    e.currentTarget.style.borderColor = '#C4956A';
                    e.currentTarget.style.boxShadow = '0 0 0 3px rgba(196,149,106,0.15)';
                  }}
                  onBlur={(e) => {
                    e.currentTarget.style.borderColor = errors.content ? '#c0392b' : '#f0dfc8';
                    e.currentTarget.style.boxShadow = 'none';
                  }}
                />
              </div>
            </FormField>

            {/* 버튼 영역 */}
            <div style={{ display: 'flex', gap: '10px', marginTop: '4px' }}>
              <Button
                type="button"
                variant="weak"
                color="dark"
                onClick={onClose}
                htmlStyle={{ flex: 1, height: '44px' }}
              >
                취소
              </Button>
              <Button
                type="submit"
                variant="fill"
                color="primary"
                loading={isSubmitting}
                htmlStyle={{
                  flex: 2, height: '44px',
                  background: 'linear-gradient(135deg, #C4956A, #a07040)',
                  boxShadow: '0 4px 12px rgba(196,149,106,0.35)',
                }}
              >
                {mode === 'create' ? '기록 추가하기' : '수정 완료'}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </>
  );
};

export default BrewingLogFormModal;

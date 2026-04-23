import React, { useState } from 'react';
import type { BrewingFormData, BrewingStatus } from '../types';
import { Button, Select, Input, FormField } from '@/shared/components/common';

// ────────────────────────────────────────────────────────────────
// BrewingCreateModal - 새 양조 일지 등록 모달
// ────────────────────────────────────────────────────────────────

interface BrewingCreateModalProps {
  mode?: 'create' | 'edit';
  initialData?: BrewingFormData;
  onClose: () => void;
  onSubmit: (data: BrewingFormData) => void;
}

const STATUS_OPTIONS: { value: BrewingStatus; label: string }[] = [
  { value: 'preparing', label: '준비 중' },
  { value: 'fermenting', label: '발효 중' },
  { value: 'aging', label: '숙성 중' },
  { value: 'completed', label: '완성' },
];

const TODAY = new Date().toISOString().split('T')[0];

const DEFAULT_FORM: BrewingFormData = {
  name: '',
  recipe: '',
  recipeSource: '',
  startDate: TODAY,
  expectedEndDate: '',
  status: 'preparing',
  volume: '',
  memo: '',
};

const BrewingCreateModal: React.FC<BrewingCreateModalProps> = ({
  mode = 'create',
  initialData,
  onClose,
  onSubmit,
}) => {
  const [form, setForm] = useState<BrewingFormData>(initialData || DEFAULT_FORM);
  const [recipeQuery, setRecipeQuery] = useState('');
  const [recipeSuggestions] = useState([
    '전통 소곡주 100일 레시피',
    '평양 감홍로 전통 레시피',
    '수수·조 문배주 전통법',
    '경주 법주 정통 레시피',
    '안동소주 증류식 레시피',
    '막걸리 쉬운 홈브루잉',
    '복분자주 여름 레시피',
  ]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [errors, setErrors] = useState<Partial<Record<keyof BrewingFormData, string>>>({});

  const filteredSuggestions = recipeQuery
    ? recipeSuggestions.filter((r) => r.includes(recipeQuery))
    : recipeSuggestions;

  const handleChange = (field: keyof BrewingFormData, value: string) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    if (errors[field]) setErrors((prev) => ({ ...prev, [field]: undefined }));
  };

  const validate = (): boolean => {
    const newErrors: typeof errors = {};
    if (!form.name.trim()) newErrors.name = '술 이름을 입력해주세요.';
    if (!form.recipe.trim()) newErrors.recipe = '레시피를 선택하거나 입력해주세요.';
    if (!form.startDate) newErrors.startDate = '시작일을 입력해주세요.';
    if (!form.expectedEndDate) newErrors.expectedEndDate = '완성 예정일을 입력해주세요.';
    if (!form.volume.trim()) newErrors.volume = '양조 용량을 입력해주세요.';
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    onSubmit(form);
  };

  return (
    /* 모달 오버레이 */
    <div
      onClick={onClose}
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(20, 10, 0, 0.55)',
        backdropFilter: 'blur(4px)',
        zIndex: 1000,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px',
      }}
    >
      {/* 모달 패널 */}
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          background: 'linear-gradient(160deg, #fffdf8 0%, #fdf6ea 100%)',
          borderRadius: '24px',
          width: '100%',
          maxWidth: '540px',
          maxHeight: '88vh',
          overflowY: 'auto',
          boxShadow: '0 24px 64px rgba(100, 60, 10, 0.25)',
          border: '1px solid #f0dfc8',
          animation: 'modalSlideIn 0.25s ease',
        }}
      >
        {/* 모달 헤더 */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            padding: '22px 24px 18px',
            borderBottom: '1px solid #f0dfc8',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '22px' }}>🏺</span>
            <div>
              <h2
                style={{
                  margin: 0,
                  fontSize: '18px',
                  fontWeight: 800,
                  color: '#2a1505',
                  letterSpacing: '-0.04em',
                }}
              >
                {mode === 'create' ? '새 양조 일지 등록' : '양조 정보 수정'}
              </h2>
              <p style={{ margin: '2px 0 0', fontSize: '12px', color: '#9a7a55' }}>
                {mode === 'create' ? '나만의 전통주 양조를 기록해보세요' : '진행 중인 양조 정보를 변경합니다'}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            style={{
              width: '32px',
              height: '32px',
              borderRadius: '50%',
              border: '1px solid #f0dfc8',
              background: '#fff',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '16px',
              color: '#9a7a55',
              transition: 'all 0.15s',
              flexShrink: 0,
            }}
          >
            ✕
          </button>
        </div>

        {/* 폼 */}
        <form onSubmit={handleSubmit} style={{ padding: '20px 24px 24px' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>

            {/* 술 이름 */}
            <FormField label="술 이름" required error={errors.name}>
              <Input
                placeholder="예) 한산 소곡주, 안동소주 ..."
                value={form.name}
                onChange={(v) => handleChange('name', v)}
                error={!!errors.name}
              />
            </FormField>

            {/* 레시피 선택 (검색형 입력) */}
            <FormField label="레시피" required error={errors.recipe}>
              <div style={{ position: 'relative' }}>
                <Input
                  placeholder="레시피 이름을 검색하거나 직접 입력..."
                  value={recipeQuery || form.recipe}
                  onChange={(v) => {
                    setRecipeQuery(v);
                    handleChange('recipe', v);
                    setShowSuggestions(true);
                  }}
                  onFocus={() => setShowSuggestions(true)}
                  onBlur={() => setTimeout(() => setShowSuggestions(false), 150)}
                  error={!!errors.recipe}
                  icon="🔍"
                />
                {showSuggestions && filteredSuggestions.length > 0 && (
                  <div
                    style={{
                      position: 'absolute',
                      top: 'calc(100% + 4px)',
                      left: 0,
                      right: 0,
                      background: '#fff',
                      border: '1px solid #f0dfc8',
                      borderRadius: '12px',
                      boxShadow: '0 8px 24px rgba(100,60,10,0.15)',
                      zIndex: 10,
                      overflow: 'hidden',
                    }}
                  >
                    {filteredSuggestions.map((s) => (
                      <button
                        key={s}
                        type="button"
                        onClick={() => {
                          handleChange('recipe', s);
                          setRecipeQuery('');
                          setShowSuggestions(false);
                        }}
                        style={{
                          display: 'block',
                          width: '100%',
                          padding: '10px 14px',
                          textAlign: 'left',
                          border: 'none',
                          background: 'transparent',
                          cursor: 'pointer',
                          fontSize: '13px',
                          color: '#5c3d1e',
                          borderBottom: '1px solid #faf0e8',
                          transition: 'background 0.1s',
                        }}
                        onMouseEnter={(e) => {
                          (e.currentTarget as HTMLButtonElement).style.background = '#fdf5e8';
                        }}
                        onMouseLeave={(e) => {
                          (e.currentTarget as HTMLButtonElement).style.background = 'transparent';
                        }}
                      >
                        🍶 {s}
                      </button>
                    ))}
                  </div>
                )}
              </div>
              {/* 선택된 레시피 표시 */}
              {form.recipe && !showSuggestions && (
                <div
                  style={{
                    marginTop: '6px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontSize: '12px',
                    color: '#7a5a30',
                  }}
                >
                  <span>✓</span>
                  <span
                    style={{
                      background: '#fdf0e0',
                      border: '1px solid #f0dfc8',
                      borderRadius: '6px',
                      padding: '2px 8px',
                    }}
                  >
                    {form.recipe}
                  </span>
                </div>
              )}
            </FormField>

            {/* 레시피 출처 */}
            <FormField label="레시피 출처">
              <Input
                placeholder="예) 한국전통주연구소, 조선왕조실록 ..."
                value={form.recipeSource}
                onChange={(v) => handleChange('recipeSource', v)}
              />
            </FormField>

            {/* 날짜 2열 */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
              <FormField label="시작일" required error={errors.startDate}>
                <Input
                  type="date"
                  value={form.startDate}
                  onChange={(v) => handleChange('startDate', v)}
                  error={!!errors.startDate}
                />
              </FormField>
              <FormField label="완성 예정일" required error={errors.expectedEndDate}>
                <Input
                  type="date"
                  value={form.expectedEndDate}
                  onChange={(v) => handleChange('expectedEndDate', v)}
                  error={!!errors.expectedEndDate}
                />
              </FormField>
            </div>

            {/* 현재 상태 + 양조 용량 2열 */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
              <FormField label="현재 상태" required>
                <Select
                  value={form.status}
                  onChange={(v) => handleChange('status', v as BrewingStatus)}
                  options={STATUS_OPTIONS}
                  fullWidth
                />
              </FormField>
              <FormField label="양조 용량" required error={errors.volume}>
                <Input
                  placeholder="예) 5L, 10L ..."
                  value={form.volume}
                  onChange={(v) => handleChange('volume', v)}
                  error={!!errors.volume}
                />
              </FormField>
            </div>

            {/* 메모 */}
            <FormField label="양조 메모">
              <textarea
                placeholder="재료 비율, 특이사항, 목표 등을 자유롭게 기록하세요..."
                value={form.memo}
                onChange={(e) => handleChange('memo', e.target.value)}
                rows={3}
                style={{
                  width: '100%',
                  padding: '10px 14px',
                  border: '1px solid #f0dfc8',
                  borderRadius: '10px',
                  background: '#fff',
                  fontSize: '13px',
                  color: '#3a2010',
                  outline: 'none',
                  resize: 'vertical',
                  fontFamily: 'inherit',
                  lineHeight: 1.6,
                  boxSizing: 'border-box',
                  transition: 'border-color 0.15s',
                }}
                onFocus={(e) => {
                  e.currentTarget.style.borderColor = '#C4956A';
                  e.currentTarget.style.boxShadow = '0 0 0 3px rgba(196,149,106,0.15)';
                }}
                onBlur={(e) => {
                  e.currentTarget.style.borderColor = '#f0dfc8';
                  e.currentTarget.style.boxShadow = 'none';
                }}
              />
            </FormField>
          </div>

          {/* 버튼 영역 */}
          <div style={{ display: 'flex', gap: '10px', marginTop: '24px' }}>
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
              htmlStyle={{
                flex: 2,
                height: '44px',
                background: 'linear-gradient(135deg, #C4956A, #a07040)',
                boxShadow: '0 4px 12px rgba(196,149,106,0.35)',
              }}
            >
              {mode === 'create' ? '🏺 양조 일지 등록하기' : '🏺 정보 수정 완료'}
            </Button>
          </div>
        </form>
      </div>

      {/* 모달 애니메이션 */}
      <style>{`
        @keyframes modalSlideIn {
          from { opacity: 0; transform: translateY(20px) scale(0.97); }
          to   { opacity: 1; transform: translateY(0) scale(1); }
        }
      `}</style>
    </div>
  );
};



export default BrewingCreateModal;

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
  volume: '0L',
  memo: '',
};

import { recipesApi } from '@/features/recipes/api';
import type { RecipeListItem, Literature } from '@/features/recipes/types';

const BrewingCreateModal: React.FC<BrewingCreateModalProps> = ({
  mode = 'create',
  initialData,
  onClose,
  onSubmit,
}) => {
  const [form, setForm] = useState<BrewingFormData>(initialData || DEFAULT_FORM);
  const [recipeQuery, setRecipeQuery] = useState('');
  const [suggestions, setSuggestions] = useState<RecipeListItem[]>([]);
  const [literatures, setLiteratures] = useState<Literature[]>([]);
  const [isLoadingSuggestions, setIsLoadingSuggestions] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [showSourceSuggestions, setShowSourceSuggestions] = useState(false);
  const [errors, setErrors] = useState<Partial<Record<keyof BrewingFormData, string>>>({});

  // ── 전체 문헌 목록 가져오기 ──
  React.useEffect(() => {
    const fetchLiteratures = async () => {
      try {
        const result = await recipesApi.getLiteratures();
        setLiteratures(result.data || []);
      } catch (err) {
        console.error('문헌 목록 로드 실패:', err);
      }
    };
    fetchLiteratures();
  }, []);

  // ── 레시피 검색 API 연동 (디바운스 적용) ──
  React.useEffect(() => {
    const fetchRecipes = async () => {
      setIsLoadingSuggestions(true);
      try {
        if (!recipeQuery.trim()) {
          const result = await recipesApi.getRecipes();
          setSuggestions(result.data || []);
        } else if (recipeQuery !== form.recipe) {
          const result = await recipesApi.searchRecipes(
            { keyword: recipeQuery },
            { page: 0, size: 40 }
          );
          setSuggestions(result.data.data || []);
        }
      } catch (err) {
        console.error('레시피 로드 실패:', err);
      } finally {
        setIsLoadingSuggestions(false);
      }
    };

    const timer = setTimeout(fetchRecipes, 200);
    return () => clearTimeout(timer);
  }, [recipeQuery, form.recipe]);

  // ── 레시피 실시간 로컬 필터링 (우선순위 정렬) ──
  const filteredSuggestions = React.useMemo(() => {
    const trimmedQuery = recipeQuery.trim();
    if (!trimmedQuery) return suggestions;
    
    const query = trimmedQuery.toLowerCase();
    return suggestions
      .filter(s => s.title.toLowerCase().includes(query))
      .sort((a, b) => {
        const aTitle = a.title.toLowerCase();
        const bTitle = b.title.toLowerCase();
        if (aTitle === query) return -1;
        if (bTitle === query) return 1;
        const aStarts = aTitle.startsWith(query);
        const bStarts = bTitle.startsWith(query);
        if (aStarts && !bStarts) return -1;
        if (!aStarts && bStarts) return 1;
        return aTitle.localeCompare(bTitle);
      });
  }, [suggestions, recipeQuery]);

  // ── 레시피 출처(문헌) 실시간 로컬 필터링 ──
  const filteredSourceSuggestions = React.useMemo(() => {
    const trimmedSource = form.recipeSource.trim();
    if (!trimmedSource) return [];
    
    const query = trimmedSource.toLowerCase();
    return literatures
      .filter(l => l.title.toLowerCase().includes(query))
      .slice(0, 10);
  }, [literatures, form.recipeSource]);

  const handleChange = (field: keyof BrewingFormData, value: any) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    if (errors[field as keyof BrewingFormData]) setErrors((prev) => ({ ...prev, [field]: undefined }));
  };

  const validate = (): boolean => {
    const newErrors: typeof errors = {};
    if (!form.name.trim()) newErrors.name = '술 이름을 입력해주세요.';
    if (!form.recipe.trim()) newErrors.recipe = '레시피를 선택하거나 입력해주세요.';
    if (!form.startDate) newErrors.startDate = '시작일을 입력해주세요.';
    if (!form.expectedEndDate) newErrors.expectedEndDate = '완성 예정일을 입력해주세요.';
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
                {showSuggestions && (filteredSuggestions.length > 0 || isLoadingSuggestions) && (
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
                      maxHeight: '220px',
                      overflowY: 'auto',
                    }}
                  >
                    {isLoadingSuggestions && filteredSuggestions.length === 0 ? (
                      <div style={{ padding: '12px', fontSize: '12px', color: '#9a7a55', textAlign: 'center' }}>
                        검색 중...
                      </div>
                    ) : (
                      filteredSuggestions.map((s) => (
                        <button
                          key={s.recipeId}
                          type="button"
                          onClick={() => {
                            handleChange('recipe', s.title);
                            handleChange('recipeId', s.recipeId);
                            setRecipeQuery(s.title);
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
                          🍶 {s.title}
                        </button>
                      ))
                    )}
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
              <div style={{ position: 'relative' }}>
                <Input
                  placeholder="예) 한국전통주연구소, 조선왕조실록 ..."
                  value={form.recipeSource}
                  onChange={(v) => handleChange('recipeSource', v)}
                  onFocus={() => setShowSourceSuggestions(true)}
                  onBlur={() => setTimeout(() => setShowSourceSuggestions(false), 200)}
                  icon="📚"
                />
                {showSourceSuggestions && filteredSourceSuggestions.length > 0 && (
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
                      maxHeight: '180px',
                      overflowY: 'auto',
                    }}
                  >
                    {filteredSourceSuggestions.map((l) => (
                      <button
                        key={l.id}
                        type="button"
                        onClick={() => {
                          handleChange('recipeSource', l.title);
                          setShowSourceSuggestions(false);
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
                        }}
                        onMouseEnter={(e) => {
                          (e.currentTarget as HTMLButtonElement).style.background = '#fdf5e8';
                        }}
                        onMouseLeave={(e) => {
                          (e.currentTarget as HTMLButtonElement).style.background = 'transparent';
                        }}
                      >
                        📖 {l.title}
                      </button>
                    ))}
                  </div>
                )}
              </div>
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

            {/* 현재 상태 */}
            <FormField label="현재 상태" required>
              <Select
                value={form.status}
                onChange={(v) => handleChange('status', v as BrewingStatus)}
                options={STATUS_OPTIONS}
                fullWidth
              />
            </FormField>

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

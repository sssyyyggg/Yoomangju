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
  const [isLoadingSuggestions, setIsLoadingSuggestions] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [errors, setErrors] = useState<Partial<Record<keyof BrewingFormData, string>>>({});
  const [literatures, setLiteratures] = useState<Literature[]>([]);

  // ── 문헌 목록 로드 ──
  React.useEffect(() => {
    const fetchLits = async () => {
      try {
        const res = await recipesApi.getLiteratures();
        setLiteratures(res.data);
      } catch (err) {
        console.error('문헌 로드 실패:', err);
      }
    };
    fetchLits();
  }, []);
  // ── 레시피 검색 API 연동 (디바운스 적용) ──
  React.useEffect(() => {
    const fetchRecipes = async () => {
      setIsLoadingSuggestions(true);
      try {
        let list: any[] = [];
        if (!recipeQuery.trim()) {
          const result = await recipesApi.searchRecipes({}, { page: 0, size: 3000 });
          list = result.data.data;
        } else if (recipeQuery !== form.recipe) {
          const result = await recipesApi.searchRecipes(
            { keyword: recipeQuery },
            { page: 0, size: 3000 }
          );
          list = result.data.data;
        } else {
          list = suggestions; // 그대로 유지
        }
        setSuggestions(list || []);
      } catch (err) {
        console.error('레시피 로드 실패:', err);
        setSuggestions([]); // 에러 발생 시 이전 데이터가 남아서 잘못된 결과(문헌명 null)를 보여주는 것 방지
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


  const handleChange = (field: keyof BrewingFormData, value: any) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    if (errors[field as keyof BrewingFormData]) setErrors((prev) => ({ ...prev, [field]: undefined }));
  };

  const validate = (): boolean => {
    const newErrors: typeof errors = {};
    if (!form.name.trim()) newErrors.name = '술 이름을 입력해주세요.';
    if (!form.recipe.trim()) newErrors.recipe = '레시피를 선택하거나 입력해주세요.';
    if (!form.literatureId) newErrors.literatureId = '문헌을 선택해주세요.' as any;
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
      className="fixed inset-0 z-[1000] flex items-center justify-center p-5"
      style={{ background: 'rgba(20, 10, 0, 0.55)', backdropFilter: 'blur(4px)' }}
    >
      {/* 모달 패널 */}
      <div
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-[540px] max-h-[88vh] overflow-y-auto rounded-[24px] border border-[#f0dfc8] shadow-[0_24px_64px_rgba(100,60,10,0.25)]"
        style={{ background: 'linear-gradient(160deg, #fffdf8 0%, #fdf6ea 100%)', animation: 'modalSlideIn 0.25s ease' }}
      >
        {/* 모달 헤더 */}
        <div className="flex items-center justify-between pt-[22px] px-6 pb-[18px] border-b border-[#f0dfc8]">
          <div className="flex items-center gap-[10px]">
            <span className="text-[22px]">🏺</span>
            <div>
              <h2 className="m-0 text-[18px] font-[800] text-[#2a1505] tracking-[-0.04em]">
                {mode === 'create' ? '새 양조 일지 등록' : '양조 정보 수정'}
              </h2>
              <p className="mt-[2px] mb-0 text-[12px] text-[#9a7a55]">
                {mode === 'create' ? '나만의 전통주 양조를 기록해보세요' : '진행 중인 양조 정보를 변경합니다'}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-full border border-[#f0dfc8] bg-white cursor-pointer flex items-center justify-center text-[16px] text-[#9a7a55] transition-all duration-150 shrink-0"
          >
            ✕
          </button>
        </div>

        {/* 폼 */}
        <form onSubmit={handleSubmit} className="pt-5 px-6 pb-6">
          <div className="flex flex-col gap-4">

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
              <div className="relative">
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
                  <div className="absolute top-[calc(100%+4px)] left-0 right-0 bg-white border border-[#f0dfc8] rounded-xl shadow-[0_8px_24px_rgba(100,60,10,0.15)] z-10 max-h-[220px] overflow-y-auto">
                    {isLoadingSuggestions && filteredSuggestions.length === 0 ? (
                      <div className="p-3 text-[12px] text-[#9a7a55] text-center">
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
                            // 문헌 정보는 title(일지 제목)이 아닌 recipeSource에 조용히 저장
                            let litTitle = '';
                            if (s.literatureTitles && s.literatureTitles.length > 0) {
                              const firstLit: any = Array.isArray(s.literatureTitles) ? s.literatureTitles[0] : s.literatureTitles;
                              litTitle = typeof firstLit === 'object' ? (firstLit.title || firstLit.name || '') : firstLit;
                            }
                            handleChange('recipeSource', litTitle);
                            
                            // 문헌 목록에서 일치하는 문헌을 찾아 자동 선택
                            const matchedLit = literatures.find(l => l.title === litTitle);
                            if (matchedLit) {
                              handleChange('literatureId', matchedLit.id);
                              handleChange('literatureName', matchedLit.title);
                            } else {
                              handleChange('literatureId', undefined);
                              handleChange('literatureName', '');
                            }
                            
                            setRecipeQuery(s.title);
                            setShowSuggestions(false);
                          }}
                          className="block w-full py-[10px] px-[14px] text-left border-none bg-transparent cursor-pointer text-[13px] text-[#5c3d1e] border-b border-[#faf0e8] transition-colors duration-100"
                          onMouseEnter={(e) => {
                            (e.currentTarget as HTMLButtonElement).style.background = '#fdf5e8';
                          }}
                          onMouseLeave={(e) => {
                            (e.currentTarget as HTMLButtonElement).style.background = 'transparent';
                          }}
                        >
                          <span className="flex items-center gap-[6px] w-full text-[#3a2010]">
                            <span className="text-[14px]">🍶</span>
                            <span className="flex flex-col items-start w-full">
                              <span className="font-semibold">{s.title}</span>
                              {(() => {
                                const lits = s.literatureTitles;
                                if (!lits) return null;
                                // 배열 내 요소가 객체(예: Literature)일 경우 title을 추출, 문자열이면 그대로 사용
                                const texts = Array.isArray(lits) 
                                  ? lits.map((l: any) => typeof l === 'object' ? (l.title || l.name || '') : l) 
                                  : [typeof lits === 'object' ? ((lits as any).title || (lits as any).name) : lits];
                                const text = texts.filter(Boolean).join(', ');
                                if (text && text !== 'None') {
                                  return <span className="text-[11px] text-[#9a7a55] font-normal">{text}</span>;
                                }
                                return null;
                              })()}
                            </span>
                          </span>
                        </button>
                      ))
                    )}
                  </div>
                )}
              </div>
              {/* 선택된 레시피 표시 */}
              {form.recipe && !showSuggestions && (
                <div className="mt-[6px] flex items-center gap-[6px] text-[12px] text-[#7a5a30]">
                  <span>✓</span>
                  <span className="bg-[#fdf0e0] border border-[#f0dfc8] rounded-md py-[2px] px-2">
                    {form.recipe}
                  </span>
                </div>
              )}
            </FormField>

            {/* 문헌 선택 */}
            <FormField label="문헌명" required error={errors.literatureId}>
              <Select
                value={form.literatureId?.toString() || ''}
                onChange={(v) => {
                  const selectedId = Number(v);
                  const selectedLit = literatures.find((l) => l.id === selectedId);
                  handleChange('literatureId', selectedId);
                  handleChange('literatureName', selectedLit?.title || '');
                }}
                options={[
                  { value: '', label: '문헌을 선택해주세요' },
                  ...literatures.map((l) => ({ value: l.id.toString(), label: l.title }))
                ]}
                fullWidth
              />
            </FormField>

            {/* 날짜 2열 */}
            <div className="grid grid-cols-2 gap-3">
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
                className="w-full py-[10px] px-[14px] border border-[#f0dfc8] rounded-[10px] bg-white text-[13px] text-[#3a2010] outline-none resize-y font-inherit leading-[1.6] box-border transition-colors duration-150 focus:border-[#C4956A] focus:shadow-[0_0_0_3px_rgba(196,149,106,0.15)]"
              />
            </FormField>
          </div>

          {/* 버튼 영역 */}
          <div className="flex gap-[10px] mt-6">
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

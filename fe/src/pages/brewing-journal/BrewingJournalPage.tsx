import React, { useState, useMemo } from 'react';
import type { BrewingFormData, BrewingRecord, BrewingLogDetailResponse } from '@/features/brewing-journal/types';
import type { ShelfFilter } from '@/features/brewing-journal/components/BrewingShelf';
import BrewingShelf from '@/features/brewing-journal/components/BrewingShelf';
import BrewingDetailPanel from '@/features/brewing-journal/components/BrewingDetailPanel';
import BrewingCreateModal from '@/features/brewing-journal/components/BrewingCreateModal';
import AppHeader from '@/shared/components/layout/AppHeader';

// ────────────────────────────────────────────────────────────────
// BrewingJournalPage - 양조 일지 메인 페이지
//
// 추후 백엔드 연동 시:
//   - MOCK_BREWING_RECORDS → GET /api/brewing-records 로 교체
//   - handleCreate → POST /api/brewing-records 로 교체
//   - handleUpdate → PATCH /api/brewing-records/:id 로 교체
//   - handleComplete → PATCH /api/brewing-records/:id { status: 'completed' } 로 교체
//   - shelfFilter → GET /api/brewing-records?status=active|completed 쿼리 파라미터로 연동
// ────────────────────────────────────────────────────────────────

import { useBrewingLogList, useRegisterBrewingLog, useUpdateBrewingLog, useDeleteBrewingLog, useCreateMemo } from '@/features/brewing-journal/hooks';
import { mapApiToRecord } from '@/features/brewing-journal/utils';

const BrewingJournalPage: React.FC = () => {
  // ── 서버 데이터 가져오기 ──
  const { data: apiResponse, isLoading } = useBrewingLogList();
  
  // API 공통 응답 규격({ data: [] })에서 목록 추출 후 프론트엔드용 레코드 형식으로 변환
  const records: BrewingRecord[] = useMemo(() => {
    const list = apiResponse?.data || [];

    return list.map((apiItem: BrewingLogDetailResponse) => {
      const record = mapApiToRecord(apiItem);
      const localUpdated = localStorage.getItem(`brewing_update_${record.id}`);
      if (localUpdated) {
        record.createdAt = localUpdated;
      }
      return record;
    });
  }, [apiResponse]);

  // ── 선반 필터: 'active'(미완성) | 'completed'(완성) ──
  const [shelfFilter, setShelfFilter] = useState<ShelfFilter>('active');

  // ── 선택된 항아리 ID ──
  const [selectedId, setSelectedId] = useState<string | null>(null);

  // 데이터가 로드된 후 초기 선택값 설정
  React.useEffect(() => {
    if (!selectedId && records.length > 0) {
      const firstActive = records.find((r: BrewingRecord) => r.status !== 'completed');
      if (firstActive) setSelectedId(firstActive.id);
    }
  }, [records, selectedId]);

  // ── 모달 제어 ──
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalMode, setModalMode] = useState<'create' | 'edit'>('create');
  const [showCompletionReward, setShowCompletionReward] = useState(false);

  // ── API 뮤테이션 훅 ──
  const { mutate: registerLog } = useRegisterBrewingLog();
  const { mutate: updateLog } = useUpdateBrewingLog();
  const { mutate: deleteLog } = useDeleteBrewingLog();
  const { mutate: createMemo } = useCreateMemo();

  // ── 필터링된 선반 목록 ──
  const filteredRecords = useMemo(() => {
    return shelfFilter === 'completed'
      ? records.filter((r: BrewingRecord) => r.status === 'completed')
      : records.filter((r: BrewingRecord) => r.status !== 'completed');
  }, [records, shelfFilter]);

  // ── 배지용 전체 카운트 ──
  const allCount = useMemo(() => ({
    active: records.filter((r: BrewingRecord) => r.status !== 'completed').length,
    completed: records.filter((r: BrewingRecord) => r.status === 'completed').length,
  }), [records]);

  // ── 선택된 레코드 ──
  const selectedRecord = useMemo(() => 
    records.find((r: BrewingRecord) => r.id === selectedId) ?? null
  , [records, selectedId]);

  // ── 필터 변경 시 선택 ID 자동 조정 ──
  const handleFilterChange = (filter: ShelfFilter) => {
    setShelfFilter(filter);
    const nextList = filter === 'completed'
      ? records.filter((r: BrewingRecord) => r.status === 'completed')
      : records.filter((r: BrewingRecord) => r.status !== 'completed');
    if (!nextList.find((r: BrewingRecord) => r.id === selectedId)) {
      setSelectedId(nextList[0]?.id ?? null);
    }
  };

  // ────────────────────────────────────────────────────────────────
  // CRUD 핸들러
  // ────────────────────────────────────────────────────────────────

  // ── 새 양조 일지 생성 ──
  const handleCreate = (formData: BrewingFormData) => {
    // 시작일이 미래인지 판별
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const startDate = new Date(formData.startDate);
    startDate.setHours(0, 0, 0, 0);
    const isFuture = startDate > today;

    registerLog({
      recipeId: formData.recipeId || 1, 
      literatureId: formData.literatureId || undefined,
      title: formData.name,
      startDate: formData.startDate,
      expectedEndDate: formData.expectedEndDate,
      status: 'IN_PROGRESS', // 백엔드에서 무조건 IN_PROGRESS로 강제 생성함
    }, {
      onSuccess: (response: any) => {
        const newLogId = response?.data?.logId ?? response?.logId;
        if (newLogId) {
          setSelectedId(String(newLogId));

          // 미래 날짜인 경우: 생성 직후 강제로 상태를 PREPARING으로 변경하는 업데이트 요청
          if (isFuture) {
            updateLog({
              logId: newLogId,
              data: {
                recipeId: formData.recipeId!,
                literatureId: formData.literatureId || undefined,
                title: formData.name,
                startDate: formData.startDate,
                expectedEndDate: formData.expectedEndDate,
                status: 'PREPARING',
              }
            });
          }

          createMemo({
            logId: newLogId,
            data: {
              title: isFuture ? '양조 준비' : '양조 시작',
              content: isFuture ? '양조 시작을 기다리고 있습니다.' : '전통주 양조를 시작했습니다.',
            }
          }, {
            onSuccess: () => {
              setIsModalOpen(false);
            }
          });
        } else {
          setIsModalOpen(false);
        }
      }
    });
  };

  // ── 양조 정보 수정 ──
  const handleUpdate = (formData: BrewingFormData) => {
    if (!selectedId) return;
    updateLog({
      logId: Number(selectedId),
      data: {
        recipeId: formData.recipeId!,
        literatureId: formData.literatureId || undefined,
        title: formData.name,
        startDate: formData.startDate,
        expectedEndDate: formData.expectedEndDate,
        status: formData.status === 'completed' ? 'COMPLETED' : 'IN_PROGRESS',
      }
    }, {
      onSuccess: () => {
        if (selectedId) {
          localStorage.setItem(`brewing_update_${selectedId}`, new Date().toISOString());
        }
        setIsModalOpen(false);
      }
    });
  };

  // ── 완성으로 표시 ──
  const handleComplete = (recordId: string) => {
    const record = records.find((r: BrewingRecord) => r.id === recordId);
    if (!record) return;

    updateLog({
      logId: Number(recordId),
      data: {
        recipeId: record.recipeId || 1, // 기존 레시피 ID 유지, 없으면 1
        literatureId: record.literatureId || undefined, // 0 대신 undefined 전송
        title: record.name,
        startDate: record.startDate,
        expectedEndDate: record.expectedEndDate,
        status: 'COMPLETED',
      }
    }, {
      onSuccess: () => {
        localStorage.setItem(`brewing_update_${recordId}`, new Date().toISOString());
        const nextActiveRecord = records.find(
          (item: BrewingRecord) => item.id !== recordId && item.status !== 'completed'
        );
        setSelectedId(nextActiveRecord?.id ?? null);
        setShowCompletionReward(true);
      }
    });
  };

  // ── 양조 일지 삭제 ──
  const handleDelete = (recordId: string) => {
    deleteLog(Number(recordId), {
      onSuccess: () => {
        setSelectedId(null);
      }
    });
  };

  return (
    <div
      className="brewing-journal-container w-full flex flex-col bg-[linear-gradient(160deg,#fffdf9_0%,#fdf5e6_60%,#f9edd8_100%)] bg-fixed font-['Pretendard_Variable',Pretendard,-apple-system,BlinkMacSystemFont,'Noto_Sans_KR',sans-serif] lg:h-screen lg:overflow-hidden"
    >
      <style>{`
        @media (min-width: 1025px) {
          .brewing-journal-aside::-webkit-scrollbar { display: none; }
        }
      `}</style>

      {/* ── 공통 네비게이션 헤더 ── */}
      <AppHeader />

      {/* ── 본문: 2컬럼 레이아웃 ── */}
      <main
        className="brewing-journal-main flex-1 overflow-hidden max-w-[1440px] mx-auto w-full grid grid-cols-[540px_1fr] gap-6 p-[20px_28px_24px] max-[1024px]:grid-cols-1 max-[1024px]:p-[16px_12px_40px] max-[1024px]:h-auto max-[1024px]:overflow-visible"
      >
        {/* 왼쪽: 양조 선반 + 필터 토글 */}
        <aside className="brewing-journal-aside lg:h-full lg:overflow-y-auto lg:[scrollbar-width:none] lg:[-ms-overflow-style:none] max-[1024px]:h-[720px] max-[1024px]:min-h-[720px] max-[1024px]:overflow-visible max-[1024px]:mb-8 max-[1024px]:shadow-[0_4px_20px_rgba(0,0,0,0.1)] rounded-[20px]">
          <BrewingShelf
            records={filteredRecords}
            allCount={allCount}
            activeFilter={shelfFilter}
            onFilterChange={handleFilterChange}
            selectedId={selectedId}
            onSelect={setSelectedId}
            onAddNew={() => {
              setModalMode('create');
              setIsModalOpen(true);
            }}
          />
        </aside>

        {/* 오른쪽: 상세 정보 패널 */}
        <section
          className="brewing-journal-section flex flex-col bg-[linear-gradient(160deg,#fffefb_0%,#fdf9f2_100%)] rounded-[20px] p-6 border border-[#f0e8d8] shadow-[0_4px_24px_rgba(120,80,30,0.08)] lg:h-full lg:overflow-hidden max-[1024px]:h-auto max-[1024px]:overflow-visible"
        >
          {/* 패널 헤더 */}
          <div className="flex items-center justify-between mb-5 pb-4 border-b border-[#f0e8d8]">
            <div className="flex items-center gap-2">
              <span className="text-[16px]">📋</span>
              <span className="text-[14px] font-bold text-[#3a2010] tracking-[-0.03em]">
                양조 상세 정보
              </span>
            </div>
            {selectedRecord && (
              <div className="text-[11px] text-[#9a7a55] bg-[#fdf0e0] border border-[#f0dfc8] rounded-[99px] py-[3px] px-[10px]">
                최근 업데이트: {(() => {
                  const localUpdated = localStorage.getItem(`brewing_update_${selectedRecord.id}`);
                  const displayDate = localUpdated ? new Date(localUpdated) : new Date(selectedRecord.createdAt);
                  return displayDate.toLocaleDateString('ko-KR');
                })()}
              </div>
            )}
          </div>

          <BrewingDetailPanel
            record={selectedRecord}
            onComplete={handleComplete}
            onDeleteRecord={handleDelete}
            onEditRecord={() => {
              setModalMode('edit');
              setIsModalOpen(true);
            }}
          />
          
          {/* 로딩 오버레이 */}
          {isLoading && (
            <div className="absolute inset-0 bg-white/50 backdrop-blur-[2px] flex items-center justify-center z-50 rounded-[20px]">
              <div className="text-[#C4956A] font-bold">데이터를 불러오는 중...</div>
            </div>
          )}
        </section>
      </main>

      {/* ── 등록/수정 모달 ── */}
      {isModalOpen && (
        <BrewingCreateModal
          mode={modalMode}
          initialData={modalMode === 'edit' && selectedRecord ? {
            name: selectedRecord.name,
            recipeId: selectedRecord.recipeId,
            recipe: selectedRecord.recipe,
            recipeSource: selectedRecord.recipeSource || '',
            literatureId: selectedRecord.literatureId,
            literatureName: selectedRecord.literatureName,
            startDate: selectedRecord.startDate,
            expectedEndDate: selectedRecord.expectedEndDate,
            status: selectedRecord.status,
            volume: selectedRecord.volume,
          } : undefined}
          onClose={() => setIsModalOpen(false)}
          onSubmit={modalMode === 'create' ? handleCreate : handleUpdate}
        />
      )}

      {showCompletionReward && (
        <div className="fixed inset-0 z-[1300] flex items-center justify-center bg-black/25 px-4">
          <div className="w-full max-w-[360px] rounded-3xl border border-[#f0dfc8] bg-white px-6 py-6 text-center shadow-[0_16px_40px_rgba(60,40,20,0.18)]">
            <p className="m-0 text-[18px] font-extrabold text-[#2a1505]">제조 완료</p>
            <p className="mb-5 mt-2 text-[14px] font-semibold leading-[1.6] text-[#7a5a30]">
              경험치 10XP를 얻었습니다.
            </p>
            <button
              type="button"
              onClick={() => setShowCompletionReward(false)}
              className="h-10 rounded-full bg-[#C4956A] px-6 text-[14px] font-bold text-white shadow-[0_4px_12px_rgba(196,149,106,0.35)] transition hover:bg-[#a9784f]"
            >
              확인
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default BrewingJournalPage;

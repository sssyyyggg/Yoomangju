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
    registerLog({
      recipeId: formData.recipeId || 1, 
      literatureId: formData.literatureId || undefined,
      title: formData.name,
      startDate: formData.startDate,
      expectedEndDate: formData.expectedEndDate,
      status: 'IN_PROGRESS',
    }, {
      onSuccess: (response: any) => {
        // Axios interceptor에 따라 response.data 객체 안에 있거나, response 최상단에 있을 수 있음
        const newLogId = response?.data?.logId ?? response?.logId;
        if (newLogId) {
          createMemo({
            logId: newLogId,
            data: {
              title: '양조 시작',
              content: '전통주 양조를 시작했습니다.',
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
        recipeId: formData.recipeId || 1,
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
      className="brewing-journal-container"
      style={{
        width: '100%',
        background: 'linear-gradient(160deg, #fffdf9 0%, #fdf5e6 60%, #f9edd8 100%)',
        backgroundAttachment: 'fixed',
        fontFamily:
          "'Pretendard Variable', Pretendard, -apple-system, BlinkMacSystemFont, 'Noto Sans KR', sans-serif",
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      <style>{`
        /* 데스크톱: 독립 스크롤 레이아웃 */
        @media (min-width: 1025px) {
          .brewing-journal-container {
            height: 100vh;
            overflow: hidden;
          }
          .brewing-journal-main {
            flex: 1;
            overflow: hidden;
          }
          .brewing-journal-aside {
            height: 100%;
            overflow-y: auto;
            scrollbar-width: none;
            -ms-overflow-style: none;
          }
          .brewing-journal-aside::-webkit-scrollbar { display: none; }
          .brewing-journal-section {
            height: 100%;
            overflow: hidden;
          }
        }

        /* 모바일/태블릿: 전체 스크롤 레이아웃 */
        @media (max-width: 1024px) {
          .brewing-journal-container {
            height: auto;
            overflow: visible;
          }
          .brewing-journal-main {
            grid-template-columns: 1fr !important;
            padding: 16px 12px 40px !important; /* 모바일 패딩 최적화 */
            height: auto !important;
            overflow: visible !important;
          }
          .brewing-journal-aside {
            height: 720px !important; /* 선반 이미지가 보일 수 있도록 충분한 높이 부여 */
            min-height: 720px !important;
            overflow: visible !important;
            margin-bottom: 32px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1); /* 모바일에서 구분감 부여 */
          }
          .brewing-journal-section {
            height: auto !important;
            overflow: visible !important;
          }
        }
      `}</style>

      {/* ── 공통 네비게이션 헤더 ── */}
      <AppHeader />

      {/* ── 본문: 2컬럼 레이아웃 ── */}
      <main
        className="brewing-journal-main"
        style={{
          maxWidth: '1440px',
          margin: '0 auto',
          padding: '20px 28px 24px',
          display: 'grid',
          gridTemplateColumns: '540px 1fr',
          gap: '24px',
          width: '100%',
        }}
      >
        {/* 왼쪽: 양조 선반 + 필터 토글 */}
        <aside className="brewing-journal-aside" style={{ borderRadius: '20px' }}>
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
          className="brewing-journal-section"
          style={{
            display: 'flex',
            flexDirection: 'column',
            background: 'linear-gradient(160deg, #fffefb 0%, #fdf9f2 100%)',
            borderRadius: '20px',
            padding: '24px',
            border: '1px solid #f0e8d8',
            boxShadow: '0 4px 24px rgba(120,80,30,0.08)',
          }}
        >
          {/* 패널 헤더 */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              marginBottom: '20px',
              paddingBottom: '16px',
              borderBottom: '1px solid #f0e8d8',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '16px' }}>📋</span>
              <span
                style={{
                  fontSize: '14px',
                  fontWeight: 700,
                  color: '#3a2010',
                  letterSpacing: '-0.03em',
                }}
              >
                양조 상세 정보
              </span>
            </div>
            {selectedRecord && (
              <div
                style={{
                  fontSize: '11px',
                  color: '#9a7a55',
                  background: '#fdf0e0',
                  border: '1px solid #f0dfc8',
                  borderRadius: '99px',
                  padding: '3px 10px',
                }}
              >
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
    </div>
  );
};

export default BrewingJournalPage;

import React, { useState, useMemo } from 'react';
import type { BrewingRecord, BrewingFormData, BrewingLogEntry } from '@/features/brewing-journal/types';
import type { BrewingStage } from '@/features/brewing-journal/types';
import type { ShelfFilter } from '@/features/brewing-journal/components/BrewingShelf';
import { MOCK_BREWING_RECORDS } from '@/features/brewing-journal/mockData';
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

const BrewingJournalPage: React.FC = () => {
  // ── 전체 양조 기록 (로컬 → 추후 서버 상태로 교체) ──
  const [records, setRecords] = useState<BrewingRecord[]>(MOCK_BREWING_RECORDS);

  // ── 선반 필터: 'active'(미완성) | 'completed'(완성) ──
  // 추후 백엔드 연동 시 이 값으로 쿼리 파라미터를 전달합니다.
  const [shelfFilter, setShelfFilter] = useState<ShelfFilter>('active');

  // ── 선택된 항아리 ID ──
  const [selectedId, setSelectedId] = useState<string | null>(
    // 초기 선택: 미완성 첫 번째 항아리
    MOCK_BREWING_RECORDS.find((r) => r.status !== 'completed')?.id ?? null,
  );

  // ── 모달 제어 ──
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalMode, setModalMode] = useState<'create' | 'edit'>('create');

  // ── 필터링된 선반 목록 (useMemo로 최적화) ──
  // 추후 백엔드 연동 시 이 목록을 API 응답으로 교체합니다.
  const filteredRecords = useMemo(() => {
    return shelfFilter === 'completed'
      ? records.filter((r) => r.status === 'completed')
      : records.filter((r) => r.status !== 'completed');
  }, [records, shelfFilter]);

  // ── 배지용 전체 카운트 ──
  const allCount = useMemo(() => ({
    active: records.filter((r) => r.status !== 'completed').length,
    completed: records.filter((r) => r.status === 'completed').length,
  }), [records]);

  // ── 선택된 레코드 ──
  const selectedRecord = records.find((r) => r.id === selectedId) ?? null;

  // ── 필터 변경 시 선택 ID 자동 조정 ──
  const handleFilterChange = (filter: ShelfFilter) => {
    setShelfFilter(filter);
    // 현재 선택된 항아리가 변경된 필터 목록에 없으면 첫 번째 항목으로 재선택
    const nextList = filter === 'completed'
      ? records.filter((r) => r.status === 'completed')
      : records.filter((r) => r.status !== 'completed');
    if (!nextList.find((r) => r.id === selectedId)) {
      setSelectedId(nextList[0]?.id ?? null);
    }
  };

  // ────────────────────────────────────────────────────────────────
  // CRUD 핸들러
  // ────────────────────────────────────────────────────────────────

  // ── 새 양조 일지 생성 ──
  const handleCreate = (formData: BrewingFormData) => {
    const newRecord: BrewingRecord = {
      id: `brew-${Date.now()}`,
      name: formData.name,
      status: formData.status,
      progress: getInitialProgress(formData.status),
      recipe: formData.recipe,
      recipeSource: formData.recipeSource || undefined,
      startDate: formData.startDate,
      expectedEndDate: formData.expectedEndDate,
      volume: formData.volume,
      memo: formData.memo || undefined,
      stages: buildDefaultStages(formData.status),
      logs: [
        {
          id: `log-${Date.now()}`,
          date: formData.startDate,
          title: '양조 시작',
          content: formData.memo
            ? `${formData.memo}`
            : `${formData.volume} 규모로 양조를 시작했습니다.`,
          author: '나',
        },
      ],
      createdAt: new Date().toISOString(),
    };

    setRecords((prev) => [...prev, newRecord]);
    // 생성 후 해당 필터로 이동하고 선택
    const newFilter: ShelfFilter = newRecord.status === 'completed' ? 'completed' : 'active';
    setShelfFilter(newFilter);
    setSelectedId(newRecord.id);
    setIsModalOpen(false);
  };

  // ── 양조 정보 수정 ──
  // 추후 PATCH /api/brewing-records/:id 로 교체
  const handleUpdate = (formData: BrewingFormData) => {
    if (!selectedId) return;
    setRecords((prev) =>
      prev.map((r) => (r.id === selectedId ? { ...r, ...formData } : r))
    );
    setIsModalOpen(false);
  };

  // ── 완성으로 표시 ──
  // 추후 PATCH /api/brewing-records/:id { status: 'completed', progress: 100 } 로 교체
  const handleComplete = (recordId: string) => {
    setRecords((prev) =>
      prev.map((r) =>
        r.id === recordId
          ? {
              ...r,
              status: 'completed' as const,
              progress: 100,
              stages: r.stages.map((s) => ({ ...s, completed: true, current: false })),
            }
          : r
      )
    );
    // 미완성 필터 상태면 완성 처리 후 해당 항아리가 목록에서 사라지므로 선택 해제
    if (shelfFilter === 'active') {
      const nextActive = records
        .filter((r) => r.status !== 'completed' && r.id !== recordId);
      setSelectedId(nextActive[0]?.id ?? null);
    }
  };

  // ── 양조 기록(로그) 변경 동기화 ──
  // 추후 PATCH /api/brewing-records/:id/logs 로 교체
  const handleLogsChange = (recordId: string, logs: BrewingLogEntry[]) => {
    setRecords((prev) =>
      prev.map((r) => (r.id === recordId ? { ...r, logs } : r))
    );
  };

  // ── 양조 단계 변경 동기화 ──
  // 추후 PATCH /api/brewing-records/:id/stages 로 교체
  const handleStagesChange = (
    recordId: string,
    stages: BrewingStage[],
    progress: number
  ) => {
    setRecords((prev) =>
      prev.map((r) => (r.id === recordId ? { ...r, stages, progress } : r))
    );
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
                최근 업데이트: {new Date(selectedRecord.createdAt).toLocaleDateString('ko-KR')}
              </div>
            )}
          </div>

          <BrewingDetailPanel
            record={selectedRecord}
            onLogsChange={handleLogsChange}
            onStagesChange={handleStagesChange}
            onComplete={handleComplete}
            onEditRecord={() => {
              setModalMode('edit');
              setIsModalOpen(true);
            }}
          />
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
            startDate: selectedRecord.startDate,
            expectedEndDate: selectedRecord.expectedEndDate,
            status: selectedRecord.status,
            volume: selectedRecord.volume,
            memo: selectedRecord.memo || '',
          } : undefined}
          onClose={() => setIsModalOpen(false)}
          onSubmit={modalMode === 'create' ? handleCreate : handleUpdate}
        />
      )}
    </div>
  );
};

// ────────────────────────────────────────────────────────────────
// 유틸: 상태에 따른 초기 진행률 계산
// ────────────────────────────────────────────────────────────────
function getInitialProgress(status: string): number {
  switch (status) {
    case 'preparing':  return 5;
    case 'fermenting': return 40;
    case 'aging':      return 75;
    case 'completed':  return 100;
    default:           return 0;
  }
}

// ────────────────────────────────────────────────────────────────
// 유틸: 기본 양조 단계 생성
// ────────────────────────────────────────────────────────────────
function buildDefaultStages(status: string) {
  const allStages = [
    { id: 's1', label: '재료 준비' },
    { id: 's2', label: '밑술 담기' },
    { id: 's3', label: '덧술 담기' },
    { id: 's4', label: '1차 발효' },
    { id: 's5', label: '2차 발효' },
    { id: 's6', label: '숙성' },
    { id: 's7', label: '여과 · 완성' },
  ];

  const completedCount: Record<string, number> = {
    preparing: 0,
    fermenting: 3,
    aging: 5,
    completed: 7,
    failed: 0,
  };
  const done = completedCount[status] ?? 0;

  return allStages.map((s, idx) => ({
    ...s,
    completed: idx < done,
    current: idx === done && status !== 'completed',
  }));
}

export default BrewingJournalPage;

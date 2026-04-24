import React, { useState } from 'react';
import type { BrewingRecord, BrewingStage, BrewingLogEntry } from '../types';
import { STATUS_LABEL } from '../mockData';
import { Badge, Button } from '@/shared/components/common';
import BrewingLogFormModal from './BrewingLogFormModal';
import BrewingLogTimeline from './BrewingLogTimeline';
import StageStepper from './StageStepper';
import IconButton from './IconButton';
import SimilarLiquorMindMap, { type SimilarLiquor } from './SimilarLiquorMindMap';
import { calcElapsedDays, calcRemainDays, formatDate } from '../utils';

// ────────────────────────────────────────────────────────────────
// 임시 유사 전통주 목업 데이터 (추후 AI 추천 API로 교체)
// ────────────────────────────────────────────────────────────────
const MOCK_SIMILAR_LIQUORS: Record<string, SimilarLiquor[]> = {
  '한산 소곡주': [
    { id: 'sim-1', name: '동정춘', similarity: 88, keyword: '찹쌀 베이스', reason: '발효 기간과 당도 유사' },
    { id: 'sim-2', name: '호산춘', similarity: 75, keyword: '밑술/덧술 비율', reason: '비슷한 양조 기법' },
    { id: 'sim-3', name: '이화주', similarity: 62, keyword: '고농도 발효', reason: '누룩 사용 방식' },
  ],
  '감홍로': [
    { id: 'sim-4', name: '이강주', similarity: 92, keyword: '전통 소주', reason: '약재 혼합 증류' },
    { id: 'sim-5', name: '죽력고', similarity: 85, keyword: '조선 3대 명주', reason: '특수 부재료 사용' },
    { id: 'sim-6', name: '진도 홍주', similarity: 78, keyword: '붉은 빛깔', reason: '지초/홍국 사용' },
  ],
  'default': [
    { id: 'sim-7', name: '백하주', similarity: 80, keyword: '찹쌀 베이스', reason: '효모 특성' },
    { id: 'sim-8', name: '석탄주', similarity: 72, keyword: '풍부한 향', reason: '발효 공정' },
    { id: 'sim-9', name: '삼양주', similarity: 65, keyword: '세 번 덧술', reason: '숙성 방식' },
  ]
};

// ────────────────────────────────────────────────────────────────
// 뱃지 색상 매핑
// ────────────────────────────────────────────────────────────────
const getBadgeColor = (status: string): 'grey' | 'blue' | 'green' | 'red' => {
  switch (status) {
    case 'fermenting': return 'blue';
    case 'aging':      return 'green';
    case 'completed':  return 'red';
    default:           return 'grey';
  }
};

// ────────────────────────────────────────────────────────────────
// BrewingDetailPanel Props
// ────────────────────────────────────────────────────────────────
interface BrewingDetailPanelProps {
  record: BrewingRecord | null;
  onLogsChange?: (recordId: string, logs: BrewingLogEntry[]) => void;
  /** 양조 상세 정보 자체를 수정할 때 호출 */
  onEditRecord?: (record: BrewingRecord) => void;
  /** 양조 단계가 변경될 때 호출 — 추후 PATCH /api/brewing-records/:id/stages 로 교체 */
  onStagesChange?: (recordId: string, stages: BrewingStage[], progress: number) => void;
  /** 해당 양조를 '완성'으로 표시할 때 호출 — 추후 PATCH /api/brewing-records/:id { status: 'completed' } 로 교체 */
  onComplete?: (recordId: string) => void;
}

type ModalState =
  | { open: false }
  | { open: true; mode: 'create' }
  | { open: true; mode: 'edit'; target: BrewingLogEntry };

// ────────────────────────────────────────────────────────────────
// BrewingDetailPanel — 오른쪽 상세 정보 패널 (메인)
// ────────────────────────────────────────────────────────────────
const BrewingDetailPanel: React.FC<BrewingDetailPanelProps> = ({
  record, onLogsChange, onEditRecord, onStagesChange, onComplete,
}) => {
  const [logs, setLogs] = useState<BrewingLogEntry[]>(record?.logs ?? []);
  const [modal, setModal] = useState<ModalState>({ open: false });
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);

  // record 변경 시 로컬 상태 초기화
  React.useEffect(() => {
    setLogs(record?.logs ?? []);
    setModal({ open: false });
    setDeleteConfirmId(null);
  }, [record?.id]);

  if (!record) return <EmptyDetailState />;

  const elapsedDays = calcElapsedDays(record.startDate);
  const remainDays  = calcRemainDays(record.expectedEndDate);

  // ── 로그 CRUD 핸들러 ──────────────────────────────────────────
  const handleAddLog = (data: Omit<BrewingLogEntry, 'id'>) => {
    const updated = [...logs, { ...data, id: `log-${Date.now()}` }];
    setLogs(updated);
    onLogsChange?.(record.id, updated);
    setModal({ open: false });
  };

  const handleEditLog = (data: Omit<BrewingLogEntry, 'id'>) => {
    if (modal.open && modal.mode === 'edit') {
      const updated = logs.map((l) => l.id === modal.target.id ? { ...l, ...data } : l);
      setLogs(updated);
      onLogsChange?.(record.id, updated);
    }
    setModal({ open: false });
  };

  const handleDeleteLog = (id: string) => {
    const updated = logs.filter((l) => l.id !== id);
    setLogs(updated);
    onLogsChange?.(record.id, updated);
    setDeleteConfirmId(null);
  };

  // ── 양조 단계 클릭 핸들러 ─────────────────────────────────────
  const handleStageClick = (clickedIdx: number) => {
    const newStages = record.stages.map((s, idx) => ({
      ...s,
      completed: idx < clickedIdx,
      current: idx === clickedIdx,
    }));
    const newProgress = Math.round(
      ((clickedIdx + (clickedIdx === record.stages.length - 1 ? 1 : 0.5)) / record.stages.length) * 100
    );
    onStagesChange?.(record.id, newStages, newProgress);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', height: '100%', overflowY: 'auto', paddingRight: '2px' }}>

      {/* ── 상단: 이름 + 상태 배지 + 진행률 ── */}
      <div style={{ background: 'linear-gradient(135deg, #fff8f0 0%, #fef3e2 100%)', borderRadius: '16px', padding: '20px 22px', border: '1px solid #f0dfc8', boxShadow: '0 2px 12px rgba(180,130,70,0.08)' }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '14px' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <h1 style={{ margin: 0, fontSize: '22px', fontWeight: 800, color: '#2a1505', letterSpacing: '-0.04em', lineHeight: 1.2 }}>
                {record.name}
              </h1>
              <IconButton title="정보 수정" icon="✏️" onClick={() => onEditRecord?.(record)} />
            </div>
            <p style={{ margin: '4px 0 0', fontSize: '12px', color: '#9a7a55' }}>
              {record.recipeSource ?? record.recipe}
            </p>
          </div>
          <Badge color={getBadgeColor(record.status)} size="small" variant="fill">
            {STATUS_LABEL[record.status] ?? '알 수 없음'}
          </Badge>
        </div>

        {/* 진행률 바 */}
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
            <span style={{ fontSize: '12px', color: '#7a5a30', fontWeight: 600 }}>양조 진행률</span>
            <span style={{ fontSize: '13px', fontWeight: 800, color: '#C4956A' }}>{record.progress}%</span>
          </div>
          <div style={{ height: '8px', borderRadius: '99px', background: '#f0e0c8', overflow: 'hidden' }}>
            <div style={{ height: '100%', width: `${record.progress}%`, borderRadius: '99px', background: 'linear-gradient(90deg, #C4956A, #e0a870)', transition: 'width 0.6s ease', boxShadow: '0 1px 4px rgba(196,149,106,0.5)' }} />
          </div>
        </div>
      </div>

      {/* ── 핵심 정보 그리드 ── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
        <InfoCard icon="📖" label="레시피"      value={record.recipe} />
        <InfoCard icon="🫙" label="양조 용량"   value={record.volume} />
        <InfoCard icon="📅" label="시작일"      value={formatDate(record.startDate)} />
        <InfoCard icon="🎯" label="완성 예정일" value={formatDate(record.expectedEndDate)} />
        <InfoCard icon="⏱️" label="경과 일수"  value={`${elapsedDays}일`} highlight />
        <InfoCard
          icon="⏳"
          label={remainDays >= 0 ? '남은 일수' : '초과 일수'}
          value={remainDays >= 0 ? `${remainDays}일 남음` : `${Math.abs(remainDays)}일 초과`}
          highlight={remainDays < 0}
        />
      </div>

      {/* ── 양조 단계 ── */}
      <StageStepper stages={record.stages} onStageClick={handleStageClick} />

      {/* ── 메모 ── */}
      {record.memo && (
        <div style={{ background: '#fffdf7', border: '1px solid #f0e0c8', borderRadius: '14px', padding: '14px 18px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
            <span style={{ fontSize: '14px' }}>📝</span>
            <span style={{ fontSize: '13px', fontWeight: 700, color: '#5c3d1e' }}>양조 메모</span>
          </div>
          <p style={{ margin: 0, fontSize: '13px', color: '#7a5a30', lineHeight: 1.65 }}>{record.memo}</p>
        </div>
      )}

      {/* ── 양조 기록 타임라인 ── */}
      <BrewingLogTimeline
        logs={logs}
        onAdd={() => setModal({ open: true, mode: 'create' })}
        onEdit={(log) => setModal({ open: true, mode: 'edit', target: log })}
        onDeleteRequest={(id) => setDeleteConfirmId(id)}
        deleteConfirmId={deleteConfirmId}
        onDeleteConfirm={handleDeleteLog}
        onDeleteCancel={() => setDeleteConfirmId(null)}
      />

      {/* ── 유사 전통주 추천 (Mind Map) ── */}
      <SimilarLiquorMindMap
        currentLiquorName={record.name}
        similarLiquors={MOCK_SIMILAR_LIQUORS[record.name] || MOCK_SIMILAR_LIQUORS['default']}
        onNodeClick={(liquor) => console.log('Clicked similar liquor:', liquor)}
      />

      {/* ── 완성 처리 배너 (미완성 상태일 때만 표시) ── */}
      {record.status !== 'completed' && onComplete && (
        <div style={{ padding: '16px 18px', background: 'linear-gradient(135deg, #f0fff4 0%, #e8f8ef 100%)', border: '1px solid #a7f3d0', borderRadius: '14px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px' }}>
            <div>
              <p style={{ margin: 0, fontSize: '13px', fontWeight: 700, color: '#065f46' }}>한 업이 완성되었나요?</p>
              <p style={{ margin: '2px 0 0', fontSize: '11px', color: '#34d399' }}>제조 완료를 클릭하면 '완성' 선반으로 이동됩니다.</p>
            </div>
            <Button
              size="small" variant="fill" color="primary"
              onClick={() => onComplete(record.id)}
              htmlStyle={{ background: 'linear-gradient(135deg, #059669, #047857)', boxShadow: '0 3px 10px rgba(5,150,105,0.35)', color: '#fff', borderRadius: '10px', padding: '8px 16px', fontSize: '13px', fontWeight: 700, whiteSpace: 'nowrap', flexShrink: 0 }}
            >
              제조 완료
            </Button>
          </div>
        </div>
      )}

      {/* ── 기록 추가/편집 모달 ── */}
      {modal.open && (
        <BrewingLogFormModal
          mode={modal.mode}
          initialData={modal.mode === 'edit' ? modal.target : null}
          onClose={() => setModal({ open: false })}
          onSubmit={modal.mode === 'create' ? handleAddLog : handleEditLog}
        />
      )}
    </div>
  );
};

// ────────────────────────────────────────────────────────────────
// EmptyDetailState — 항아리 미선택 시 빈 상태
// ────────────────────────────────────────────────────────────────
const EmptyDetailState: React.FC = () => (
  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', gap: '14px', color: '#c0a880' }}>
    <span style={{ fontSize: '56px', opacity: 0.5 }}>🏺</span>
    <div style={{ textAlign: 'center' }}>
      <p style={{ margin: 0, fontSize: '15px', fontWeight: 600, color: '#b89a78' }}>항아리를 선택해주세요</p>
      <p style={{ margin: '6px 0 0', fontSize: '12px', color: '#d0b898' }}>
        왼쪽 선반에서 항아리를 클릭하면<br />양조 상세 정보가 표시됩니다.
      </p>
    </div>
  </div>
);

// ────────────────────────────────────────────────────────────────
// InfoCard — 정보 표시 카드 (2열 그리드)
// ────────────────────────────────────────────────────────────────
interface InfoCardProps {
  icon: string;
  label: string;
  value: string;
  highlight?: boolean;
}

const InfoCard: React.FC<InfoCardProps> = ({ icon, label, value, highlight }) => (
  <div style={{ background: '#fff', borderRadius: '12px', padding: '12px 14px', border: `1px solid ${highlight ? '#f0dfc8' : '#f0ece4'}`, boxShadow: highlight ? '0 2px 8px rgba(196,149,106,0.12)' : '0 1px 4px rgba(0,0,0,0.04)' }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '5px' }}>
      <span style={{ fontSize: '13px' }}>{icon}</span>
      <span style={{ fontSize: '11px', color: '#9a8070', fontWeight: 600 }}>{label}</span>
    </div>
    <p style={{ margin: 0, fontSize: '14px', fontWeight: 700, color: highlight ? '#C4956A' : '#3a2010', letterSpacing: '-0.02em' }}>
      {value}
    </p>
  </div>
);

export default BrewingDetailPanel;

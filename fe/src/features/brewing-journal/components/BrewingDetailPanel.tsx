import React, { useState } from 'react';
import type { BrewingRecord, BrewingLogEntry } from '../types';
import { STATUS_LABEL } from '../mockData';
import { Badge, Button } from '@/shared/components/common';
import BrewingLogFormModal from './BrewingLogFormModal';
import BrewingLogTimeline from './BrewingLogTimeline';
import IconButton from './IconButton';
import { calcElapsedDays, calcRemainDays, formatDate } from '../utils';

// 레시피 군집(AI 추천) 연동을 위한 Import
import { useRecipeCluster } from '../../recipes/hooks';
import SimilarRecipeSection from '../../recipes/components/SimilarRecipeSection';
import { useCreateMemo, useDeleteMemo, useUpdateMemo } from '../hooks';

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
  /** 양조 상세 정보 자체를 수정할 때 호출 */
  onEditRecord?: (record: BrewingRecord) => void;
  /** 양조 일지 삭제 시 호출 */
  onDeleteRecord?: (recordId: string) => void;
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
  record, onEditRecord, onDeleteRecord, onComplete,
}) => {
  const [logs, setLogs] = useState<BrewingLogEntry[]>(record?.logs ?? []);
  const [modal, setModal] = useState<ModalState>({ open: false });
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);
  
  const { mutate: createMemo } = useCreateMemo();
  const { mutate: deleteMemo } = useDeleteMemo();
  const { mutate: updateMemo } = useUpdateMemo();

  // AI 군집 추천 데이터 패치 (record 변경 시 hook 호출이 보장되도록 최상단 배치)
  const { data: clusterData, isLoading: isClusterLoading } = useRecipeCluster(record?.mappingKey);

  // record 변경 시 로컬 상태 초기화
  React.useEffect(() => {
    setLogs(record?.logs ?? []);
    setModal({ open: false });
    setDeleteConfirmId(null);
  }, [record]);

  if (!record) return <EmptyDetailState />;

  const elapsedDays = calcElapsedDays(record.startDate);
  const remainDays  = calcRemainDays(record.expectedEndDate);

  // ── 로그 CRUD 핸들러 ──────────────────────────────────────────
  const handleAddLog = (data: Omit<BrewingLogEntry, 'id'>) => {
    if (!record) return;
    createMemo({
      logId: Number(record.id),
      data: {
        title: data.title,
        content: data.content,
      }
    }, {
      onSuccess: () => {
        setModal({ open: false });
      }
    });
  };

  const handleEditLog = (data: Omit<BrewingLogEntry, 'id'>) => {
    if (!record || !modal.open || modal.mode !== 'edit') return;
    
    const targetId = modal.target.id;
    if (targetId.startsWith('init-')) {
      alert('기본 시작 기록은 수정할 수 없습니다.');
      setModal({ open: false });
      return;
    }

    updateMemo({
      logId: Number(record.id),
      memoId: Number(targetId),
      data: {
        title: data.title,
        content: data.content,
      }
    }, {
      onSuccess: () => {
        setModal({ open: false });
      }
    });
  };

  const handleDeleteLog = (id: string) => {
    if (!record) return;
    if (id.startsWith('init-')) {
      alert('기본 시작 기록은 삭제할 수 없습니다.');
      setDeleteConfirmId(null);
      return;
    }

    deleteMemo({
      logId: Number(record.id),
      memoId: Number(id)
    }, {
      onSuccess: () => {
        setDeleteConfirmId(null);
      }
    });
  };

  return (
    <div className="flex flex-col gap-4 h-full overflow-y-auto pr-[2px]">

      {/* ── 상단: 이름 + 상태 배지 ── */}
      <div className="rounded-2xl py-5 px-[22px] border border-[#f0dfc8]" style={{ background: 'linear-gradient(135deg, #fff8f0 0%, #fef3e2 100%)', boxShadow: '0 2px 12px rgba(180,130,70,0.08)' }}>
        <div className="flex items-center justify-between">
          <div className="flex-1">
            <div className="flex items-center gap-[10px]">
              <h1 className="m-0 text-[22px] font-[800] text-[#2a1505] tracking-[-0.04em] leading-[1.2]">
                {record.name}
              </h1>
              <div className="flex gap-1">
                <IconButton title="정보 수정" icon="✏️" onClick={() => onEditRecord?.(record)} />
                <IconButton title="일지 삭제" icon="🗑️" danger onClick={() => {
                  if (window.confirm('이 양조 일지를 정말 삭제하시겠습니까?')) {
                    onDeleteRecord?.(record.id);
                  }
                }} />
              </div>
            </div>
            <p className="mt-1 mb-0 text-[12px] text-[#9a7a55]">
              {record.recipeSource ?? record.recipe}
            </p>
          </div>
          <Badge color={getBadgeColor(record.status)} size="small" variant="fill">
            {STATUS_LABEL[record.status] ?? '알 수 없음'}
          </Badge>
        </div>
      </div>

      {/* ── 핵심 정보 그리드 ── */}
      <div className="grid grid-cols-2 gap-[10px]">
        <InfoCard icon="📖" label="레시피"      value={record.recipe} />
        <InfoCard icon="📜" label="문헌명"      value={record.literatureName || record.recipeSource || '알 수 없음'} />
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

      {/* ── 메모 ── */}
      {record.memo && (
        <div className="bg-[#fffdf7] border border-[#f0e0c8] rounded-[14px] py-[14px] px-[18px]">
          <div className="flex items-center gap-[6px] mb-2">
            <span className="text-[14px]">📝</span>
            <span className="text-[13px] font-bold text-[#5c3d1e]">양조 메모</span>
          </div>
          <p className="m-0 text-[13px] text-[#7a5a30] leading-[1.65]">{record.memo}</p>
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

      {/* ── 유사 전통주 추천 (AI 연동) ── */}
      <SimilarRecipeSection
        items={clusterData?.data?.result ?? (clusterData as any)?.result ?? []}
        isLoading={isClusterLoading}
      />

      {/* ── 완성 처리 배너 (미완성 상태일 때만 표시) ── */}
      {record.status !== 'completed' && onComplete && (
        <div className="py-4 px-[18px] border border-[#a7f3d0] rounded-[14px]" style={{ background: 'linear-gradient(135deg, #f0fff4 0%, #e8f8ef 100%)' }}>
          <div className="flex items-center justify-between gap-3">
            <div>
              <p className="m-0 text-[13px] font-bold text-[#065f46]">한 업이 완성되었나요?</p>
              <p className="mt-[2px] mb-0 text-[11px] text-[#34d399]">제조 완료를 클릭하면 '완성' 선반으로 이동됩니다.</p>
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
  <div className="flex flex-col items-center justify-center h-full gap-[14px] text-[#c0a880]">
    <span className="text-[56px] opacity-50">🏺</span>
    <div className="text-center">
      <p className="m-0 text-[15px] font-semibold text-[#b89a78]">항아리를 선택해주세요</p>
      <p className="mt-[6px] mb-0 text-[12px] text-[#d0b898]">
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
  <div className={`bg-white rounded-xl py-3 px-[14px] border ${highlight ? 'border-[#f0dfc8] shadow-[0_2px_8px_rgba(196,149,106,0.12)]' : 'border-[#f0ece4] shadow-[0_1px_4px_rgba(0,0,0,0.04)]'}`}>
    <div className="flex items-center gap-[5px] mb-[5px]">
      <span className="text-[13px]">{icon}</span>
      <span className="text-[11px] text-[#9a8070] font-semibold">{label}</span>
    </div>
    <p className={`m-0 text-[14px] font-bold tracking-[-0.02em] ${highlight ? 'text-[#C4956A]' : 'text-[#3a2010]'}`}>
      {value}
    </p>
  </div>
);

export default BrewingDetailPanel;

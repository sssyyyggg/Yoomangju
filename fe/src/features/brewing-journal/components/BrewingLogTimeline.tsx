import React from 'react';
import type { BrewingLogEntry } from '../types';
import { Button } from '@/shared/components/common';
import IconButton from './IconButton';
import { formatDate } from '../utils';

// ────────────────────────────────────────────────────────────────
// BrewingLogTimeline — 양조 기록 타임라인 + CRUD
//
// 추후 백엔드 연동 시:
//   - logs → GET /api/brewing-records/:id/logs 로 교체
//   - onAdd/onEdit → POST/PATCH /api/brewing-records/:id/logs 로 교체
//   - onDeleteConfirm → DELETE /api/brewing-records/:id/logs/:logId 로 교체
// ────────────────────────────────────────────────────────────────

interface BrewingLogTimelineProps {
  logs: BrewingLogEntry[];
  onAdd: () => void;
  onEdit: (log: BrewingLogEntry) => void;
  onDeleteRequest: (id: string) => void;
  deleteConfirmId: string | null;
  onDeleteConfirm: (id: string) => void;
  onDeleteCancel: () => void;
}

const BrewingLogTimeline: React.FC<BrewingLogTimelineProps> = ({
  logs, onAdd, onEdit, onDeleteRequest, deleteConfirmId, onDeleteConfirm, onDeleteCancel,
}) => {
  const reversed = [...logs].reverse();

  return (
    <div className="bg-white rounded-[14px] py-4 px-[18px] border border-[#f0ece4] shadow-[0_1px_6px_rgba(0,0,0,0.04)]">
      {/* 헤더 행 */}
      <div className="flex items-center gap-[6px] mb-[14px]">
        <span className="text-[14px]">📜</span>
        <span className="text-[13px] font-bold text-[#5c3d1e]">양조 기록</span>
        <span className="ml-1 text-[11px] text-[#c0a880] bg-[#faf5ee] border border-[#f0e0c8] rounded-full py-[2px] px-2 font-semibold">
          {logs.length}건
        </span>
        <div className="ml-auto">
          <Button
            size="small"
            variant="weak"
            color="primary"
            onClick={onAdd}
            htmlStyle={{
              background: 'linear-gradient(135deg, rgba(196,149,106,0.12), rgba(196,149,106,0.18))',
              color: '#8a5a28',
              border: '1px solid rgba(196,149,106,0.3)',
              borderRadius: '8px',
              fontSize: '12px',
              fontWeight: 700,
              gap: '4px',
              height: '30px',
              padding: '0 10px',
            }}
          >
            <span className="text-[13px]">＋</span> 기록 추가
          </Button>
        </div>
      </div>

      {/* 타임라인 목록 */}
      {logs.length === 0 ? (
        <div className="text-center py-6 text-[#c0a880]">
          <p className="m-0 text-[13px]">아직 기록이 없습니다.</p>
          <p className="mt-1 mb-0 text-[12px] text-[#d0b898]">위의 기록 추가 버튼을 눌러 시작해보세요!</p>
        </div>
      ) : (
        <div className="flex flex-col gap-0">
          {reversed.map((log, idx) => (
            <div key={log.id}>
              {/* 삭제 확인 인라인 배너 */}
              {deleteConfirmId === log.id && (
                <div className="bg-[#fff5f5] border border-[#fecaca] rounded-[10px] py-[10px] px-[14px] mb-2 flex items-center justify-between gap-2">
                  <span className="text-[12px] text-[#c0392b] font-semibold">
                    이 기록을 삭제할까요?
                  </span>
                  <div className="flex gap-[6px]">
                    <Button size="small" variant="weak" color="dark" onClick={onDeleteCancel}
                      htmlStyle={{ height: '28px', padding: '0 10px', fontSize: '12px' }}>
                      취소
                    </Button>
                    <Button size="small" variant="fill" color="danger" onClick={() => onDeleteConfirm(log.id)}
                      htmlStyle={{ height: '28px', padding: '0 10px', fontSize: '12px' }}>
                      삭제
                    </Button>
                  </div>
                </div>
              )}

              {/* 로그 항목 */}
              <div className={`flex gap-3 relative ${idx < reversed.length - 1 ? 'pb-4' : 'pb-0'}`}>
                {/* 타임라인 점 + 선 */}
                <div className="flex flex-col items-center shrink-0 w-4">
                  <div className={`w-[10px] h-[10px] rounded-full shrink-0 ${idx === 0 ? 'bg-[#C4956A] border-2 border-[#f0dfc8] shadow-[0_0_0_3px_rgba(196,149,106,0.15)]' : 'bg-[#e0c9a8] border-2 border-[#f5ece0]'}`} />
                  {idx < reversed.length - 1 && (
                    <div className="flex-1 w-[1px] mt-[3px] bg-gradient-to-b from-[#e0c9a8] to-[#f0e4d0]" />
                  )}
                </div>

                {/* 로그 내용 */}
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[11px] font-bold text-[#3a2010] tracking-[-0.02em]">
                      {log.title}
                    </span>
                    <span className="text-[10px] text-[#c0a880]">{formatDate(log.date)}</span>
                    <div className="ml-auto flex gap-[2px] opacity-70">
                      <IconButton title="편집" icon="✏️" onClick={() => onEdit(log)} />
                      <IconButton title="삭제" icon="🗑️" onClick={() => onDeleteRequest(log.id)} danger />
                    </div>
                  </div>
                  <p className="m-0 text-[12px] text-[#7a6050] leading-[1.6] bg-[#fdfaf5] rounded-lg py-2 px-[10px] border border-[#f5eadc]">
                    {log.content}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default BrewingLogTimeline;

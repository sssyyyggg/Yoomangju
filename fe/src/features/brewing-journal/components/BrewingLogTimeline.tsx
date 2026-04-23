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
    <div style={{ background: '#fff', borderRadius: '14px', padding: '16px 18px', border: '1px solid #f0ece4', boxShadow: '0 1px 6px rgba(0,0,0,0.04)' }}>
      {/* 헤더 행 */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '14px' }}>
        <span style={{ fontSize: '14px' }}>📜</span>
        <span style={{ fontSize: '13px', fontWeight: 700, color: '#5c3d1e' }}>양조 기록</span>
        <span
          style={{
            marginLeft: '4px', fontSize: '11px', color: '#c0a880',
            background: '#faf5ee', border: '1px solid #f0e0c8',
            borderRadius: '99px', padding: '2px 8px', fontWeight: 600,
          }}
        >
          {logs.length}건
        </span>
        <div style={{ marginLeft: 'auto' }}>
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
            <span style={{ fontSize: '13px' }}>＋</span> 기록 추가
          </Button>
        </div>
      </div>

      {/* 타임라인 목록 */}
      {logs.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '24px 0', color: '#c0a880' }}>
          <p style={{ margin: 0, fontSize: '13px' }}>아직 기록이 없습니다.</p>
          <p style={{ margin: '4px 0 0', fontSize: '12px', color: '#d0b898' }}>위의 기록 추가 버튼을 눌러 시작해보세요!</p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0' }}>
          {reversed.map((log, idx) => (
            <div key={log.id}>
              {/* 삭제 확인 인라인 배너 */}
              {deleteConfirmId === log.id && (
                <div
                  style={{
                    background: '#fff5f5', border: '1px solid #fecaca',
                    borderRadius: '10px', padding: '10px 14px',
                    marginBottom: '8px',
                    display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px',
                  }}
                >
                  <span style={{ fontSize: '12px', color: '#c0392b', fontWeight: 600 }}>
                    이 기록을 삭제할까요?
                  </span>
                  <div style={{ display: 'flex', gap: '6px' }}>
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
              <div
                style={{
                  display: 'flex', gap: '12px',
                  paddingBottom: idx < reversed.length - 1 ? '16px' : '0',
                  position: 'relative',
                }}
              >
                {/* 타임라인 점 + 선 */}
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', flexShrink: 0, width: '16px' }}>
                  <div
                    style={{
                      width: '10px', height: '10px', borderRadius: '50%',
                      background: idx === 0 ? '#C4956A' : '#e0c9a8',
                      border: idx === 0 ? '2px solid #f0dfc8' : '2px solid #f5ece0',
                      flexShrink: 0,
                      boxShadow: idx === 0 ? '0 0 0 3px rgba(196,149,106,0.15)' : 'none',
                    }}
                  />
                  {idx < reversed.length - 1 && (
                    <div style={{ flex: 1, width: '1px', background: 'linear-gradient(180deg, #e0c9a8, #f0e4d0)', marginTop: '3px' }} />
                  )}
                </div>

                {/* 로그 내용 */}
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                    <span style={{ fontSize: '11px', fontWeight: 700, color: '#3a2010', letterSpacing: '-0.02em' }}>
                      {log.title}
                    </span>
                    <span style={{ fontSize: '10px', color: '#c0a880' }}>{formatDate(log.date)}</span>
                    <div style={{ marginLeft: 'auto', display: 'flex', gap: '2px', opacity: 0.7 }}>
                      <IconButton title="편집" icon="✏️" onClick={() => onEdit(log)} />
                      <IconButton title="삭제" icon="🗑️" onClick={() => onDeleteRequest(log.id)} danger />
                    </div>
                  </div>
                  <p
                    style={{
                      margin: 0, fontSize: '12px', color: '#7a6050', lineHeight: 1.6,
                      background: '#fdfaf5', borderRadius: '8px', padding: '8px 10px',
                      border: '1px solid #f5eadc',
                    }}
                  >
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

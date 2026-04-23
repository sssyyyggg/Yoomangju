import React from 'react';
import type { BrewingStage } from '../types';

// ────────────────────────────────────────────────────────────────
// StageStepper — 양조 단계 인터랙티브 스테퍼
//
// 추후 백엔드 연동 시:
//   - onStageClick 핸들러에서 PATCH /api/brewing-records/:id/stages 호출로 교체
// ────────────────────────────────────────────────────────────────

interface StageStepperProps {
  stages: BrewingStage[];
  onStageClick?: (idx: number) => void;
}

const StageStepper: React.FC<StageStepperProps> = ({ stages, onStageClick }) => (
  <div style={{ background: '#fff', borderRadius: '14px', padding: '16px 18px', border: '1px solid #f0ece4', boxShadow: '0 1px 6px rgba(0,0,0,0.04)' }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' }}>
      <span style={{ fontSize: '14px' }}>🔄</span>
      <span style={{ fontSize: '13px', fontWeight: 700, color: '#5c3d1e' }}>양조 단계</span>
      <span style={{ marginLeft: 'auto', fontSize: '10px', color: '#c0a880' }}>단계를 클릭하여 업데이트</span>
    </div>
    <div style={{ display: 'flex', alignItems: 'center', paddingTop: '10px' }}>
      {stages.map((stage, idx) => (
        <React.Fragment key={stage.id}>
          <div
            onClick={() => onStageClick?.(idx)}
            style={{
              display: 'flex', flexDirection: 'column', alignItems: 'center',
              gap: '5px', flex: 1, minWidth: 0, cursor: 'pointer',
              transition: 'transform 0.15s ease',
            }}
            onMouseEnter={(e) => (e.currentTarget.style.transform = 'translateY(-2px)')}
            onMouseLeave={(e) => (e.currentTarget.style.transform = 'translateY(0)')}
          >
            <div
              style={{
                width: '28px', height: '28px', borderRadius: '50%',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: '11px', fontWeight: 700, flexShrink: 0,
                background: stage.completed ? 'linear-gradient(135deg, #C4956A, #a07040)' : stage.current ? '#fff' : '#f5efe8',
                border: stage.current ? '2px solid #C4956A' : stage.completed ? 'none' : '2px solid #e8d5c0',
                color: stage.completed ? '#fff' : stage.current ? '#C4956A' : '#c0a880',
                boxShadow: stage.current ? '0 0 0 3px rgba(196,149,106,0.2)' : 'none',
                transition: 'all 0.3s ease',
              }}
            >
              {stage.completed ? '✓' : idx + 1}
            </div>
            <span style={{
              fontSize: '9px',
              color: stage.completed ? '#7a5a30' : stage.current ? '#C4956A' : '#c0a880',
              textAlign: 'center', lineHeight: 1.3,
              fontWeight: stage.current ? 800 : 600,
              maxWidth: '44px', wordBreak: 'keep-all',
              transition: 'all 0.2s',
            }}>
              {stage.label}
            </span>
          </div>
          {idx < stages.length - 1 && (
            <div style={{ height: '2px', flex: '0 0 8px', background: stages[idx + 1].completed || stage.completed ? 'linear-gradient(90deg, #C4956A, #e0b880)' : '#e8d5c0', marginBottom: '22px', transition: 'background 0.3s ease' }} />
          )}
        </React.Fragment>
      ))}
    </div>
  </div>
);

export default StageStepper;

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
  <div className="bg-white rounded-[14px] py-4 px-[18px] border border-[#f0ece4] shadow-[0_1px_6px_rgba(0,0,0,0.04)]">
    <div className="flex items-center gap-[6px] mb-[6px]">
      <span className="text-[14px]">🔄</span>
      <span className="text-[13px] font-bold text-[#5c3d1e]">양조 단계</span>
      <span className="ml-auto text-[10px] text-[#c0a880]">단계를 클릭하여 업데이트</span>
    </div>

    <div className="flex items-center pt-[10px]">
      {stages.map((stage, idx) => (
        <React.Fragment key={stage.id}>
          <div
            onClick={() => onStageClick?.(idx)}
            className="flex flex-col items-center gap-[5px] flex-1 min-w-0 cursor-pointer transition-transform duration-150 ease-in-out"
            onMouseEnter={(e) => (e.currentTarget.style.transform = 'translateY(-2px)')}
            onMouseLeave={(e) => (e.currentTarget.style.transform = 'translateY(0)')}
          >
            {/* 단계 원형 뱃지 */}
            <div
              className="w-7 h-7 rounded-full flex items-center justify-center text-[11px] font-bold shrink-0 transition-all duration-300 ease-in-out"
              style={{
                background: stage.completed
                  ? 'linear-gradient(135deg, #C4956A, #a07040)'
                  : stage.current ? '#fff' : '#f5efe8',
                border: stage.current
                  ? '2px solid #C4956A'
                  : stage.completed ? 'none' : '2px solid #e8d5c0',
                color: stage.completed ? '#fff' : stage.current ? '#C4956A' : '#c0a880',
                boxShadow: stage.current ? '0 0 0 3px rgba(196,149,106,0.2)' : 'none',
              }}
            >
              {stage.completed ? '✓' : idx + 1}
            </div>

            {/* 단계 레이블 */}
            <span
              className="text-[9px] text-center leading-[1.3] break-keep max-w-[44px] transition-all duration-200"
              style={{
                color: stage.completed ? '#7a5a30' : stage.current ? '#C4956A' : '#c0a880',
                fontWeight: stage.current ? 800 : 600,
              }}
            >
              {stage.label}
            </span>
          </div>

          {/* 단계 사이 연결선 */}
          {idx < stages.length - 1 && (
            <div
              className="h-[2px] shrink-0 mb-[22px] transition-colors duration-300 ease-in-out"
              style={{
                flex: '0 0 8px',
                background: stages[idx + 1].completed || stage.completed
                  ? 'linear-gradient(90deg, #C4956A, #e0b880)'
                  : '#e8d5c0',
              }}
            />
          )}
        </React.Fragment>
      ))}
    </div>
  </div>
);

export default StageStepper;

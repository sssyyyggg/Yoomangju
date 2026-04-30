import React, { useState, useRef, useEffect, useCallback } from 'react';

// ─────────────────────────────────────────────────────────────────────────────
// SourceSearchDropdown — 문헌 출처 검색형 드롭다운
// 104개의 문헌 목록을 인라인 검색으로 필터링하여 선택합니다.
// 추후: options를 GET /api/recipes/sources API 응답으로 교체
// ─────────────────────────────────────────────────────────────────────────────

import type { Literature } from '../types';

interface SourceSearchDropdownProps {
  options: Literature[];       // 문헌 출처 목록 (ID/제목 포함)
  value: string;               // 현재 선택값 (표시용 텍스트)
  onChange: (value: any) => void;
  placeholder?: string;
}

const FILTER_ALL = '전체';

const SourceSearchDropdown: React.FC<SourceSearchDropdownProps> = ({
  options,
  value,
  onChange,
  placeholder = '문헌명을 검색하세요',
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const containerRef = useRef<HTMLDivElement>(null);
  const searchInputRef = useRef<HTMLInputElement>(null);

  const isSelected = value !== FILTER_ALL;

  // 드롭다운 외부 클릭 시 닫기
  useEffect(() => {
    if (!isOpen) return;
    const handleOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false);
        setSearchQuery('');
      }
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, [isOpen]);

  // 드롭다운 열릴 때 검색창에 포커스
  useEffect(() => {
    if (isOpen) {
      setTimeout(() => searchInputRef.current?.focus(), 60);
    }
  }, [isOpen]);

  // 검색어로 필터링된 목록
  const filteredOptions = searchQuery.trim()
    ? options.filter((opt) => opt.title.includes(searchQuery.trim()))
    : options;

  const handleSelect = useCallback(
    (opt: Literature | string) => {
      if (typeof opt === 'string') {
        onChange(FILTER_ALL);
      } else {
        // 이미 선택된 항목을 다시 누르면 해제
        if (opt.title === value) {
          onChange(FILTER_ALL);
        } else {
          onChange({ id: opt.id, title: opt.title });
        }
      }
      setIsOpen(false);
      setSearchQuery('');
    },
    [onChange, value]
  );

  const handleClear = useCallback(
    (e: React.MouseEvent) => {
      e.stopPropagation();
      onChange(FILTER_ALL);
    },
    [onChange]
  );

  const handleToggle = () => {
    setIsOpen((prev) => !prev);
    if (isOpen) setSearchQuery('');
  };

  return (
    <div
      ref={containerRef}
      style={{ position: 'relative', display: 'inline-block' }}
    >
      {/* 트리거 버튼 */}
      <button
        type="button"
        onClick={handleToggle}
        aria-expanded={isOpen}
        aria-haspopup="listbox"
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          padding: '6px 14px',
          border: isSelected
            ? '1.5px solid #C4956A'
            : `1.5px solid ${isOpen ? '#C4956A' : '#e0d0be'}`,
          borderRadius: '99px',
          background: isSelected
            ? 'linear-gradient(135deg, #C4956A, #a07040)'
            : isOpen
            ? 'rgba(196,149,106,0.06)'
            : '#fff',
          color: isSelected ? '#fff' : '#7a6050',
          fontSize: '13px',
          fontWeight: isSelected ? 700 : 500,
          cursor: 'pointer',
          transition: 'all 0.18s ease',
          whiteSpace: 'nowrap',
          boxShadow: isSelected ? '0 2px 8px rgba(196,149,106,0.35)' : 'none',
          fontFamily: 'inherit',
        }}
      >
        <span>
          {isSelected ? `📜 ${value}` : '문헌 출처'}
        </span>

        {/* 선택된 경우: X 버튼 / 아닌 경우: 화살표 */}
        {isSelected ? (
          <span
            onClick={handleClear}
            title="선택 해제"
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: '16px',
              height: '16px',
              borderRadius: '50%',
              background: 'rgba(255,255,255,0.3)',
              fontSize: '10px',
              fontWeight: 800,
              lineHeight: 1,
              flexShrink: 0,
            }}
          >
            ✕
          </span>
        ) : (
          <svg
            width="11"
            height="11"
            viewBox="0 0 24 24"
            fill="none"
            style={{
              flexShrink: 0,
              opacity: 0.5,
              transform: isOpen ? 'rotate(180deg)' : 'rotate(0deg)',
              transition: 'transform 0.2s ease',
            }}
          >
            <path
              d="M6 9L12 15L18 9"
              stroke="currentColor"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        )}
      </button>

      {/* 드롭다운 패널 */}
      {isOpen && (
        <div
          role="dialog"
          aria-label="문헌 출처 선택"
          style={{
            position: 'absolute',
            top: 'calc(100% + 8px)',
            left: 0,
            zIndex: 1000,
            width: '260px',
            background: '#fff',
            border: '1.5px solid #e8ddd0',
            borderRadius: '14px',
            boxShadow: '0 8px 32px rgba(139,115,85,0.16)',
            overflow: 'hidden',
          }}
        >
          {/* 검색창 */}
          <div
            style={{
              padding: '10px 12px',
              borderBottom: '1px solid #f0ece4',
              background: '#fffcf8',
            }}
          >
            <div style={{ position: 'relative' }}>
              <span
                style={{
                  position: 'absolute',
                  left: '10px',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  fontSize: '13px',
                  opacity: 0.45,
                  pointerEvents: 'none',
                }}
              >
                🔍
              </span>
              <input
                ref={searchInputRef}
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={placeholder}
                style={{
                  width: '100%',
                  paddingLeft: '30px',
                  paddingRight: '10px',
                  height: '34px',
                  border: '1px solid #e8ddd0',
                  borderRadius: '8px',
                  fontSize: '13px',
                  color: '#3a2010',
                  background: '#fff',
                  outline: 'none',
                  boxSizing: 'border-box',
                  fontFamily: 'inherit',
                  transition: 'border-color 0.15s',
                }}
                onFocus={(e) => (e.currentTarget.style.borderColor = '#C4956A')}
                onBlur={(e) => (e.currentTarget.style.borderColor = '#e8ddd0')}
              />
            </div>
            <p style={{ margin: '5px 0 0', fontSize: '11px', color: '#bba88a', textAlign: 'right' }}>
              {filteredOptions.length}개의 문헌
            </p>
          </div>

          {/* 목록 */}
          <ul
            role="listbox"
            aria-label="문헌 출처 목록"
            style={{
              margin: 0,
              padding: '4px 0',
              listStyle: 'none',
              maxHeight: '240px',
              overflowY: 'auto',
              scrollbarWidth: 'thin',
              scrollbarColor: '#e0d0be transparent',
            }}
          >
            {/* 전체 옵션 */}
            <SourceOption
              label="전체 (선택 해제)"
              isActive={!isSelected}
              onClick={() => handleSelect(FILTER_ALL)}
            />
            <li style={{ height: '1px', background: '#f5f0ea', margin: '2px 10px' }} />

            {/* 필터링된 문헌 목록 */}
            {filteredOptions.length > 0 ? (
              filteredOptions.map((opt) => (
                <SourceOption
                  key={opt.id}
                  label={opt.title}
                  isActive={opt.title === value}
                  onClick={() => handleSelect(opt)}
                  searchQuery={searchQuery}
                />
              ))
            ) : (
              <li
                style={{
                  padding: '16px',
                  textAlign: 'center',
                  fontSize: '13px',
                  color: '#bba88a',
                }}
              >
                검색 결과가 없습니다
              </li>
            )}
          </ul>
        </div>
      )}
    </div>
  );
};

// ── 개별 옵션 항목 ───────────────────────────────────
interface SourceOptionProps {
  label: string;
  isActive: boolean;
  onClick: () => void;
  searchQuery?: string;
}

const SourceOption: React.FC<SourceOptionProps> = ({ label, isActive, onClick, searchQuery }) => {
  const [hovered, setHovered] = useState(false);

  // 검색어 하이라이팅
  const renderLabel = () => {
    if (!searchQuery || !searchQuery.trim()) return label;
    const idx = label.indexOf(searchQuery.trim());
    if (idx === -1) return label;
    return (
      <>
        {label.slice(0, idx)}
        <mark
          style={{
            background: 'rgba(196,149,106,0.25)',
            color: '#7a4010',
            borderRadius: '2px',
            padding: '0 1px',
          }}
        >
          {label.slice(idx, idx + searchQuery.trim().length)}
        </mark>
        {label.slice(idx + searchQuery.trim().length)}
      </>
    );
  };

  return (
    <li
      role="option"
      aria-selected={isActive}
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '7px 14px',
        cursor: 'pointer',
        fontSize: '13px',
        fontWeight: isActive ? 700 : 400,
        color: isActive ? '#8a4a18' : '#4a3020',
        background: isActive
          ? 'rgba(196,149,106,0.1)'
          : hovered
          ? 'rgba(196,149,106,0.05)'
          : 'transparent',
        transition: 'background 0.12s',
        userSelect: 'none',
      }}
    >
      <span>{renderLabel()}</span>
      {isActive && (
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" style={{ flexShrink: 0, color: '#C4956A' }}>
          <path d="M5 13L9 17L19 7" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      )}
    </li>
  );
};

export default SourceSearchDropdown;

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
    <div ref={containerRef} className="relative inline-block">
      {/* 트리거 버튼 */}
      <button
        type="button"
        onClick={handleToggle}
        aria-expanded={isOpen}
        aria-haspopup="listbox"
        className={`flex items-center gap-[6px] py-[6px] px-[14px] rounded-full text-[13px] cursor-pointer transition-all duration-[180ms] ease-in-out whitespace-nowrap font-inherit ${isSelected ? 'border-[#C4956A] text-white font-bold shadow-[0_2px_8px_rgba(196,149,106,0.35)]' : `text-[#7a6050] font-medium ${isOpen ? 'border-[#C4956A] bg-[rgba(196,149,106,0.06)]' : 'border-[#e0d0be] bg-white'}`}`}
        style={{
          borderWidth: '1.5px',
          borderStyle: 'solid',
          ...(isSelected && { background: 'linear-gradient(135deg, #C4956A, #a07040)' })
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
            className="flex items-center justify-center w-4 h-4 rounded-full bg-[rgba(255,255,255,0.3)] text-[10px] font-[800] leading-none shrink-0"
          >
            ✕
          </span>
        ) : (
          <svg
            width="11"
            height="11"
            viewBox="0 0 24 24"
            fill="none"
            className={`shrink-0 opacity-50 transition-transform duration-200 ease-in-out ${isOpen ? 'rotate-180' : 'rotate-0'}`}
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
          className="absolute left-0 z-[1000] w-[260px] bg-white rounded-[14px] shadow-[0_8px_32px_rgba(139,115,85,0.16)] overflow-hidden"
          style={{ top: 'calc(100% + 8px)', border: '1.5px solid #e8ddd0' }}
        >
          {/* 검색창 */}
          <div className="py-[10px] px-[12px] border-b border-[#f0ece4] bg-[#fffcf8]">
            <div className="relative">
              <span className="absolute left-[10px] top-1/2 -translate-y-1/2 text-[13px] opacity-45 pointer-events-none">
                🔍
              </span>
              <input
                ref={searchInputRef}
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={placeholder}
                className="w-full pl-[30px] pr-[10px] h-[34px] border border-[#e8ddd0] rounded-lg text-[13px] text-[#3a2010] bg-white outline-none box-border font-inherit transition-colors duration-150 focus:border-[#C4956A]"
              />
            </div>
            <p className="mt-[5px] mb-0 text-[11px] text-[#bba88a] text-right">
              {filteredOptions.length}개의 문헌
            </p>
          </div>

          {/* 목록 */}
          <ul
            role="listbox"
            aria-label="문헌 출처 목록"
            className="m-0 py-1 px-0 list-none max-h-[240px] overflow-y-auto"
            style={{ scrollbarWidth: 'thin', scrollbarColor: '#e0d0be transparent' }}
          >
            {/* 전체 옵션 */}
            <SourceOption
              label="전체 (선택 해제)"
              isActive={!isSelected}
              onClick={() => handleSelect(FILTER_ALL)}
            />
            <li className="h-[1px] bg-[#f5f0ea] my-[2px] mx-[10px]" />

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
              <li className="p-4 text-center text-[13px] text-[#bba88a]">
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
        <mark className="bg-[rgba(196,149,106,0.25)] text-[#7a4010] rounded-sm px-[1px] py-0">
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
      className={`flex items-center justify-between py-[7px] px-[14px] cursor-pointer text-[13px] transition-colors duration-[120ms] select-none ${isActive ? 'font-bold text-[#8a4a18] bg-[rgba(196,149,106,0.1)]' : `font-normal text-[#4a3020] ${hovered ? 'bg-[rgba(196,149,106,0.05)]' : 'bg-transparent'}`}`}
    >
      <span>{renderLabel()}</span>
      {isActive && (
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" className="shrink-0 text-[#C4956A]">
          <path d="M5 13L9 17L19 7" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      )}
    </li>
  );
};

export default SourceSearchDropdown;

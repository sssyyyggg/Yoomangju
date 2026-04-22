import React, { useState, useRef } from 'react';
import {
  Badge,
  Border,
  BottomSheet,
  Button,
  Box,
  Card,
  HorizontalScroll,
  ListRow,
  Paragraph,
  Select,
  Tab,
  Top,
} from '@/shared/components/common';
import type { ListRowRef } from '@/shared/components/common';
import { adaptive, colors } from '@/shared/styles/colors';

// ─────────────────────────────────────────
// 섹션 타이틀 헬퍼
// ─────────────────────────────────────────
const Section = ({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) => (
  <div style={{ marginBottom: '2.5rem' }}>
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: '0.5rem',
        marginBottom: '1rem',
      }}
    >
      <div
        style={{
          width: '4px',
          height: '1.25rem',
          backgroundColor: colors.blue500,
          borderRadius: '2px',
        }}
      />
      <h2
        style={{
          fontSize: '1rem',
          fontWeight: 700,
          color: adaptive.grey800,
          margin: 0,
        }}
      >
        {title}
      </h2>
    </div>
    <div
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        gap: '0.75rem',
        alignItems: 'flex-start',
      }}
    >
      {children}
    </div>
  </div>
);

// ─────────────────────────────────────────
// 메인 페이지
// ─────────────────────────────────────────
const ComponentTestPage = () => {
  const [tabIndex, setTabIndex] = useState(0);
  const [selectValue, setSelectValue] = useState<string | undefined>(undefined);
  const [showBottomSheet, setShowBottomSheet] = useState(false);
  const listRowRef = useRef<ListRowRef>(null);

  const selectOptions = [
    { label: '사과', value: 'apple' },
    { label: '바나나', value: 'banana' },
    { label: '포도', value: 'grape' },
    { label: '망고 (비활성)', value: 'mango', disabled: true },
  ];

  return (
    <div
      style={{
        minHeight: '100vh',
        backgroundColor: '#f8f9fa',
        fontFamily: "'Pretendard', 'Apple SD Gothic Neo', sans-serif",
      }}
    >
      {/* 헤더 */}
      <div
        style={{
          background: `linear-gradient(135deg, ${colors.blue500}, ${colors.blue600})`,
          padding: '2rem 1.5rem',
          color: '#fff',
        }}
      >
        <p style={{ margin: 0, fontSize: '0.8rem', opacity: 0.8 }}>
          🧪 Dev-only
        </p>
        <h1 style={{ margin: '0.25rem 0 0', fontSize: '1.5rem', fontWeight: 700 }}>
          Common 컴포넌트 플레이그라운드
        </h1>
        <p style={{ margin: '0.5rem 0 0', fontSize: '0.875rem', opacity: 0.85 }}>
          shared/components/common 내 컴포넌트를 한눈에 확인합니다.
        </p>
      </div>

      <div style={{ padding: '1.5rem', maxWidth: '900px', margin: '0 auto' }}>

        {/* ── Button ── */}
        <Section title="Button">
          {/* fill */}
          {(['primary', 'danger', 'dark', 'light'] as const).map((c) => (
            <Button key={`fill-${c}`} color={c} variant="fill" size="medium">
              {c} / fill
            </Button>
          ))}
          {/* weak */}
          {(['primary', 'danger', 'dark'] as const).map((c) => (
            <Button key={`weak-${c}`} color={c} variant="weak" size="medium">
              {c} / weak
            </Button>
          ))}
          {/* sizes */}
          {(['small', 'medium', 'large', 'xlarge'] as const).map((s) => (
            <Button key={`size-${s}`} size={s}>
              {s}
            </Button>
          ))}
          {/* loading / disabled */}
          <Button loading size="medium">Loading</Button>
          <Button disabled size="medium">Disabled</Button>
          {/* full-width */}
          <div style={{ width: '100%' }}>
            <Button display="block" size="large">display=block (full width)</Button>
          </div>
        </Section>

        {/* ── Badge ── */}
        <Section title="Badge">
          {(['blue', 'red', 'grey', 'green'] as const).map((c) => (
            <Badge key={`badge-fill-${c}`} color={c} variant="fill" size="medium">
              {c} fill
            </Badge>
          ))}
          {(['blue', 'red', 'grey', 'green'] as const).map((c) => (
            <Badge key={`badge-outline-${c}`} color={c} variant="outline" size="medium">
              {c} outline
            </Badge>
          ))}
          {(['xsmall', 'small', 'medium', 'large'] as const).map((s) => (
            <Badge key={`badge-size-${s}`} size={s}>size={s}</Badge>
          ))}
          <Badge maxLength={4}>maxLength=4 텍스트 자름</Badge>
        </Section>

        {/* ── Box ── */}
        <Section title="Box">
          <Box background="white" padding="medium" radius="medium" withBorder>
            background=white, padding=medium, radius=medium, withBorder
          </Box>
          <Box background="grey" padding="medium" radius="large">
            background=grey
          </Box>
          <Box
            direction="row"
            gap="small"
            padding="small"
            background="white"
            withBorder
            radius="small"
          >
            <span>row</span>
            <span>+</span>
            <span>gap=small</span>
          </Box>
          <Box
            background="white"
            padding="medium"
            radius="medium"
            withBorder
            onClick={() => alert('Box 클릭!')}
          >
            클릭 가능한 Box (onClick)
          </Box>
        </Section>

        {/* ── Border ── */}
        <Section title="Border">
          <div style={{ width: '100%' }}>
            <p style={{ margin: '0 0 0.25rem', fontSize: '0.75rem', color: adaptive.grey500 }}>variant=full</p>
            <Border variant="full" />
            <p style={{ margin: '0.75rem 0 0.25rem', fontSize: '0.75rem', color: adaptive.grey500 }}>variant=padding24</p>
            <Border variant="padding24" />
            <p style={{ margin: '0.75rem 0 0.25rem', fontSize: '0.75rem', color: adaptive.grey500 }}>variant=height16</p>
            <Border variant="height16" />
          </div>
        </Section>

        {/* ── Card ── */}
        <Section title="Card">
          {(['none', 'low', 'medium', 'high'] as const).map((e) => (
            <Card key={`card-${e}`} elevation={e} padding="medium" htmlStyle={{ width: '160px' }}>
              <Card.Header title={<strong>elevation={e}</strong>} />
              <div style={{ padding: '0.5rem 1rem', fontSize: '0.875rem', color: adaptive.grey600 }}>
                카드 본문 내용
              </div>
              <Card.Footer>
                <Badge size="small">Footer</Badge>
              </Card.Footer>
            </Card>
          ))}
          <Card
            elevation="medium"
            clickable
            padding="medium"
            htmlStyle={{ width: '180px' }}
            onClick={() => alert('Card 클릭!')}
          >
            <Card.Media src="https://placehold.co/180x80/4CAF50/fff?text=Media" alt="미디어" height="5rem" />
            <div style={{ padding: '0.5rem', fontSize: '0.875rem' }}>clickable Card</div>
          </Card>
        </Section>

        {/* ── Select ── */}
        <Section title="Select">
          <Select
            options={selectOptions}
            value={selectValue}
            onChange={setSelectValue}
            placeholder="과일을 선택하세요"
            size="medium"
          />
          <Select options={selectOptions} placeholder="small" size="small" />
          <Select options={selectOptions} placeholder="large" size="large" />
          <Select options={selectOptions} disabled placeholder="disabled" />
          <Select
            options={selectOptions}
            fullWidth
            placeholder="fullWidth"
            htmlStyle={{ width: '100%' }}
          />
          {selectValue && (
            <p style={{ fontSize: '0.875rem', color: adaptive.grey600 }}>
              선택됨: <strong>{selectValue}</strong>
            </p>
          )}
        </Section>

        {/* ── Tab ── */}
        <Section title="Tab">
          <div style={{ width: '100%' }}>
            <Tab onChange={setTabIndex} size="large" ariaLabel="예시 탭">
              <Tab.Item selected={tabIndex === 0}>탭 1</Tab.Item>
              <Tab.Item selected={tabIndex === 1} redBean>탭 2 (redBean)</Tab.Item>
              <Tab.Item selected={tabIndex === 2}>탭 3</Tab.Item>
            </Tab>
            <div
              style={{
                padding: '1rem',
                background: '#fff',
                border: `1px solid ${adaptive.grey200}`,
                borderTop: 'none',
                fontSize: '0.875rem',
                color: adaptive.grey600,
              }}
            >
              현재 선택된 탭: {tabIndex + 1}번 탭
            </div>
          </div>
          <div style={{ width: '100%' }}>
            <p style={{ margin: '0 0 0.25rem', fontSize: '0.75rem', color: adaptive.grey500 }}>size=small</p>
            <Tab onChange={() => {}} size="small">
              <Tab.Item selected={true}>Small 탭 A</Tab.Item>
              <Tab.Item selected={false}>Small 탭 B</Tab.Item>
            </Tab>
          </div>
        </Section>

        {/* ── ListRow ── */}
        <Section title="ListRow">
          <div
            style={{
              width: '100%',
              border: `1px solid ${adaptive.grey200}`,
              borderRadius: '0.75rem',
              overflow: 'hidden',
              background: '#fff',
            }}
          >
            <ListRow
              ref={listRowRef}
              left={
                <div
                  style={{
                    width: '2.5rem',
                    height: '2.5rem',
                    borderRadius: '50%',
                    backgroundColor: colors.blue100,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '1.25rem',
                  }}
                >
                  🌿
                </div>
              }
              contents={
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.9rem' }}>기본 ListRow</div>
                  <div style={{ fontSize: '0.8rem', color: adaptive.grey500 }}>왼쪽 아이콘 + 내용</div>
                </div>
              }
              right={<Badge size="small" color="green">NEW</Badge>}
              withArrow
              withTouchEffect
              onClick={() => alert('ListRow 클릭')}
            />
            <ListRow
              contents={
                <div style={{ fontWeight: 500, fontSize: '0.9rem' }}>화살표 없는 ListRow</div>
              }
              border="none"
            />
            <ListRow
              contents={<div style={{ fontWeight: 500, fontSize: '0.9rem' }}>disabled ListRow</div>}
              disabled
              border="none"
            />
            <ListRow.Loader type="square" />
            <ListRow.Loader type="circle" />
            <ListRow.Loader type="bar" />
          </div>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <Button
              size="small"
              variant="weak"
              onClick={() => listRowRef.current?.shine()}
            >
              shine 효과
            </Button>
            <Button
              size="small"
              variant="weak"
              color="danger"
              onClick={() => listRowRef.current?.blink()}
            >
              blink 효과
            </Button>
          </div>
        </Section>

        {/* ── HorizontalScroll ── */}
        <Section title="HorizontalScroll">
          <div style={{ width: '100%' }}>
            <HorizontalScroll gap="medium" paddingHorizontal="small" paddingVertical="small">
              {[1, 2, 3, 4, 5, 6, 7].map((n) => (
                <div
                  key={n}
                  style={{
                    flexShrink: 0,
                    width: '6rem',
                    height: '4rem',
                    backgroundColor: colors.blue100,
                    borderRadius: '0.5rem',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '0.875rem',
                    fontWeight: 600,
                    color: colors.blue600,
                  }}
                >
                  item {n}
                </div>
              ))}
            </HorizontalScroll>
          </div>
        </Section>

        {/* ── Paragraph ── */}
        <Section title="Paragraph">
          <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {(['t1', 't3', 't5', 't7'] as const).map((typo) => (
              <Paragraph key={typo} typography={typo}>
                <Paragraph.Text>{typo} — 안녕하세요, 반갑습니다.</Paragraph.Text>
              </Paragraph>
            ))}
            <Paragraph typography="t5" color={colors.blue500} fontWeight="bold">
              <Paragraph.Text>color=blue500, fontWeight=bold</Paragraph.Text>
            </Paragraph>
            <Paragraph typography="t5">
              <Paragraph.Text>일반 텍스트 </Paragraph.Text>
              <Paragraph.Link href="#" type="underline">링크 underline</Paragraph.Link>
            </Paragraph>
            <Paragraph typography="t6" ellipsisAfterLines={2}>
              <Paragraph.Text>
                ellipsisAfterLines=2 — 이 텍스트는 두 줄이 넘어가면 말줄임표로 잘립니다.
                아주 긴 내용을 여기에 작성해보겠습니다. 계속 이어지는 긴 문장입니다.
              </Paragraph.Text>
            </Paragraph>
          </div>
        </Section>

        {/* ── Top ── */}
        <Section title="Top">
          <div
            style={{
              width: '100%',
              background: '#fff',
              border: `1px solid ${adaptive.grey200}`,
              borderRadius: '0.75rem',
              padding: '0 1rem',
            }}
          >
            <Top
              title={<Top.TitleParagraph>페이지 타이틀</Top.TitleParagraph>}
              subtitleBottom={
                <Top.SubtitleParagraph>부제목 예시</Top.SubtitleParagraph>
              }
              right={
                <Top.RightButton onClick={() => alert('오른쪽 버튼!')}>
                  <Badge size="small" color="blue">버튼</Badge>
                </Top.RightButton>
              }
            />
          </div>
          <div
            style={{
              width: '100%',
              background: '#fff',
              border: `1px solid ${adaptive.grey200}`,
              borderRadius: '0.75rem',
              padding: '0 1rem',
            }}
          >
            <Top
              title={<Top.TitleParagraph size={28}>큰 타이틀 (size=28)</Top.TitleParagraph>}
              lower={
                <Top.LowerCTA
                  type="2-button"
                  leftButton={
                    <Button color="primary" variant="weak" display="block" size="medium">
                      좌측 버튼
                    </Button>
                  }
                  rightButton={
                    <Button color="primary" display="block" size="medium">
                      우측 버튼
                    </Button>
                  }
                />
              }
            />
          </div>
        </Section>

        {/* ── BottomSheet ── */}
        <Section title="BottomSheet">
          <Button size="medium" onClick={() => setShowBottomSheet(true)}>
            BottomSheet 열기
          </Button>
          {showBottomSheet && (
            <BottomSheet
              title="바텀시트 타이틀"
              subtitle="서브타이틀 예시입니다"
              actions={[
                {
                  label: '확인 액션',
                  onClick: () => {
                    alert('확인!');
                    setShowBottomSheet(false);
                  },
                },
                {
                  label: '삭제 (danger)',
                  danger: true,
                  onClick: () => {
                    alert('삭제!');
                    setShowBottomSheet(false);
                  },
                },
              ]}
              onClose={() => setShowBottomSheet(false)}
            />
          )}
        </Section>

      </div>
    </div>
  );
};

export default ComponentTestPage;

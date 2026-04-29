import type { ChatRoom } from "@/features/ai-chat/types";

const nowLabel = () =>
  new Intl.DateTimeFormat("ko-KR", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date());

const makeId = () =>
  typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : Math.random().toString(36).slice(2);

export const createRoomId = makeId;
export const createTimestamp = nowLabel;

export const defaultAssistantMessage = `
안녕하세요! 저는 유망주의 AI 챗봇 **누루**예요.

궁금한 내용을 질문해 주시면 아래와 같은 방식으로 안내해 드릴 수 있어요.

- 이화주 제작 레시피 정리
- 전통주 종류와 문헌별 차이 비교
- 재료, 비율, 발효 기간 같은 핵심 정보 요약
`.trim();

export const initialRooms: ChatRoom[] = [
  {
    id: "room-1",
    title: "이화주의 제작 레시피 조회",
    preview: "멥쌀, 누룩, 발효 기간을 포함해서 정리해줘",
    messages: [
      {
        id: makeId(),
        role: "assistant",
        createdAt: nowLabel(),
        content: defaultAssistantMessage,
      },
      {
        id: makeId(),
        role: "user",
        createdAt: nowLabel(),
        content: "이화주를 담그는 레시피를 알려줘",
      },
      {
        id: makeId(),
        role: "assistant",
        createdAt: nowLabel(),
        content: `
이화주의 제작 레시피를 알려드립니다!

# 이화주 제작 레시피

## 각방별양 이화주

멥쌀 **15,000g**을 씻어 가루를 내고 구멍떡을 만든 뒤 익게 삶아 누룩가루를 섞어 함께 빚습니다. 이후 덧술을 더해 단단히 봉하고 서늘한 곳에서 발효시키면 됩니다.

### 핵심 정보
- **밑술**: 멥쌀 15,000g
- **누룩**: 10,500g
- **발효 기간**: 21일

> 문헌마다 계량 단위와 표현이 조금씩 달라질 수 있으므로, 이후에는 다른 문헌 정보도 함께 비교해 보는 것이 좋습니다.
        `.trim(),
      },
      {
        id: makeId(),
        role: "user",
        createdAt: nowLabel(),
        content: "다른 문헌의 레시피로도 알려줘",
      },
      {
        id: makeId(),
        role: "assistant",
        createdAt: nowLabel(),
        content: `
해당 레시피의 다른 문헌 정보를 보내드립니다.

# 이화주 제작 레시피 문헌 정보

- 각방별양 이화주
- 감저총식법 이화주
- 규미서 이화주
- 고사신서 이화주

어떤 문헌의 레시피를 원하시나요?
        `.trim(),
      },
      {
        id: makeId(),
        role: "user",
        createdAt: nowLabel(),
        content: "규미서의 이화주 레시피로 알려줘",
      },
    ],
  },
  {
    id: "room-2",
    title: "고슴도치가 들어간 전통주 문의",
    preview: "동물 재료가 포함된 기록은 실제 전통주 제조와 다를 수 있어요",
    messages: [
      {
        id: makeId(),
        role: "assistant",
        createdAt: nowLabel(),
        content: `
질문하신 주제는 문헌 해석이 중요합니다.

실제 제조법과 상징적 표현이 혼재할 수 있으니, 원문과 현대 해석을 함께 비교해 드릴게요.
        `.trim(),
      },
    ],
  },
  {
    id: "room-3",
    title: "전통주의 종류 및 재료 비교",
    preview: "곡물, 누룩, 발효 방식 기준으로 정리해드립니다",
    messages: [
      {
        id: makeId(),
        role: "assistant",
        createdAt: nowLabel(),
        content: `
비교를 원하는 술 이름이나 문헌명을 알려주시면 표 대신 읽기 쉬운 마크다운으로 정리해 드릴게요.
        `.trim(),
      },
    ],
  },
];

export const createEmptyRoom = (): ChatRoom => ({
  id: makeId(),
  title: "새 채팅",
  preview: "궁금한 내용을 입력하면 대화를 시작할 수 있어요.",
  messages: [
    {
      id: makeId(),
      role: "assistant",
      createdAt: nowLabel(),
      content: defaultAssistantMessage,
    },
  ],
});

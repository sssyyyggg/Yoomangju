// 챗봇 마크다운 ts
export const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

export const splitMarkdownChunks = (content: string) => content.match(/[\s\S]{1,24}/g) ?? [content];

// api response & pagination
export interface ApiResponse<T> {
  status: number;
  message: string;
  data: T;
}

export interface ApiMessageResponse {
  status: number;
  message: string;
}

export interface ApiErrorResponse {
  status?: number;
  message: string;
  errorCode?: string | number;
}

export class ApiError extends Error {
  status: number;
  error?: string | number;

  constructor(message: string, status: number, error?: string | number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.error = error;
  }
}
// export interface PageResponse<T> {
//   content: T[];
//   size: number;
//   hasNext: boolean;
// }

// export interface CursorPageRequest {
//   cursor?: string | number | null;
//   size?: number;
// }

// export interface CursorPageResponse<T> {
//   content?: T[];
//   items?: T[];
//   payments?: T[];
//   transactions?: T[];
//   transfers?: T[];
//   orders?: T[];
//   size?: number;
//   hasNext: boolean;
//   nextCursor?: string | number | Record<string, unknown> | null;
//   cursor?: string | number | Record<string, unknown> | null;
// }

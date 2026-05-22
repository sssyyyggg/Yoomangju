"""Application error contract shared by FastAPI handlers."""

from __future__ import annotations

from dataclasses import dataclass
from http import HTTPStatus


@dataclass(frozen=True)
class ErrorSpec:
    code: str
    message: str
    status_code: int
    retryable: bool


class ErrorCode:
    SESSION_LOCKED = ErrorSpec(
        code="SESSION_LOCKED",
        message="현재 세션에서 다른 요청을 처리 중입니다. 잠시 후 다시 시도해주세요.",
        status_code=HTTPStatus.CONFLICT,
        retryable=True,
    )
    REDIS_UNAVAILABLE = ErrorSpec(
        code="REDIS_UNAVAILABLE",
        message="현재 대화 세션 저장소에 연결할 수 없습니다. 잠시 후 다시 시도해주세요.",
        status_code=HTTPStatus.SERVICE_UNAVAILABLE,
        retryable=True,
    )
    MONGO_UNAVAILABLE = ErrorSpec(
        code="MONGO_UNAVAILABLE",
        message="현재 대화 로그 저장소에 연결할 수 없습니다. 잠시 후 다시 시도해주세요.",
        status_code=HTTPStatus.SERVICE_UNAVAILABLE,
        retryable=True,
    )
    UPSTREAM_LLM_ERROR = ErrorSpec(
        code="UPSTREAM_LLM_ERROR",
        message="현재 AI 응답 생성 서버에 연결할 수 없습니다. 잠시 후 다시 시도해주세요.",
        status_code=HTTPStatus.SERVICE_UNAVAILABLE,
        retryable=True,
    )
    INVALID_SESSION_PAYLOAD = ErrorSpec(
        code="INVALID_SESSION_PAYLOAD",
        message="대화 세션 정보가 올바르지 않습니다.",
        status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
        retryable=False,
    )
    VALIDATION_ERROR = ErrorSpec(
        code="VALIDATION_ERROR",
        message="요청 형식이 올바르지 않습니다.",
        status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
        retryable=False,
    )
    HTTP_ERROR = ErrorSpec(
        code="HTTP_ERROR",
        message="요청을 처리할 수 없습니다.",
        status_code=HTTPStatus.BAD_REQUEST,
        retryable=False,
    )
    INTERNAL_ERROR = ErrorSpec(
        code="INTERNAL_ERROR",
        message="서버 내부 오류가 발생했습니다.",
        status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
        retryable=False,
    )


class AIServiceError(RuntimeError):
    """Error raised when a client-facing FastAPI error response is intended."""

    def __init__(
        self,
        spec: ErrorSpec,
        *,
        message: str | None = None,
        status_code: int | None = None,
        retryable: bool | None = None,
    ):
        self.code = spec.code
        self.message = message or spec.message
        self.status_code = int(status_code or spec.status_code)
        self.retryable = spec.retryable if retryable is None else retryable
        super().__init__(self.message)

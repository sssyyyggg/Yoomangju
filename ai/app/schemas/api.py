"""Common API response schema for Spring integration."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel


T = TypeVar("T")


class ErrorDetail(BaseModel):
    code: str
    message: str
    retryable: bool


class ApiResponse(BaseModel, Generic[T]):
    success: bool
    data: T | None = None
    error: ErrorDetail | None = None


def success_response(data: T) -> ApiResponse[T]:
    return ApiResponse[T](success=True, data=data, error=None)


def error_response(code: str, message: str, retryable: bool) -> ApiResponse[None]:
    return ApiResponse[None](
        success=False,
        data=None,
        error=ErrorDetail(code=code, message=message, retryable=retryable),
    )

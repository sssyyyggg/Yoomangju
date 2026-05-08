"""FastAPI exception handlers for the Spring-compatible API contract."""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.errors import AIServiceError, ErrorCode
from app.schemas.api import error_response
from app.services.session_lock import SessionLockError


log = logging.getLogger("uvicorn.error")


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AIServiceError)
    async def handle_ai_service_error(request: Request, exc: AIServiceError):
        log.warning("AI service error: code=%s path=%s message=%s", exc.code, request.url.path, exc.message)
        return _error_json(exc.status_code, exc.code, exc.message, exc.retryable)

    @app.exception_handler(SessionLockError)
    async def handle_session_lock_error(request: Request, exc: SessionLockError):
        spec = ErrorCode.SESSION_LOCKED
        log.info("Session lock conflict: path=%s message=%s", request.url.path, exc)
        return _error_json(spec.status_code, spec.code, spec.message, spec.retryable)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError):
        spec = ErrorCode.VALIDATION_ERROR
        log.warning("Request validation error: path=%s errors=%s", request.url.path, exc.errors())
        return _error_json(spec.status_code, spec.code, spec.message, spec.retryable)

    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException):
        spec = ErrorCode.HTTP_ERROR
        message = str(exc.detail) if exc.detail else spec.message
        log.warning("HTTP error: status=%s path=%s detail=%s", exc.status_code, request.url.path, exc.detail)
        return _error_json(exc.status_code, spec.code, message, spec.retryable)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):
        spec = ErrorCode.INTERNAL_ERROR
        log.error(
            "Unhandled AI server error: path=%s",
            request.url.path,
            exc_info=(type(exc), exc, exc.__traceback__),
        )
        return _error_json(spec.status_code, spec.code, spec.message, spec.retryable)


def _error_json(status_code: int, code: str, message: str, retryable: bool) -> JSONResponse:
    body = error_response(code=code, message=message, retryable=retryable)
    return JSONResponse(status_code=int(status_code), content=body.model_dump())

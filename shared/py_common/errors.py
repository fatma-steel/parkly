"""Application-level errors and FastAPI exception handlers."""

from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Structured domain error.

    Example::

        raise ConflictError("SPOT_OCCUPIED", "Spot is already occupied")
    """

    def __init__(
        self,
        code: str,
        message: str,
        status: int = 400,
        details: Any = None,
        *,
        status_code: int | None = None,
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status_code if status_code is not None else status
        self.details = details

    @property
    def status_code(self) -> int:
        """Compatibility alias for FastAPI-style code."""

        return self.status


class NotFoundError(AppError):
    def __init__(self, code: str = "NOT_FOUND", message: str = "Resource not found", details: Any = None):
        super().__init__(code, message, 404, details)


class ConflictError(AppError):
    def __init__(self, code: str = "CONFLICT", message: str = "Resource conflict", details: Any = None):
        super().__init__(code, message, 409, details)


class UnauthorizedError(AppError):
    def __init__(self, code: str = "UNAUTHORIZED", message: str = "Authentication required", details: Any = None):
        super().__init__(code, message, 401, details)


class ForbiddenError(AppError):
    def __init__(self, code: str = "FORBIDDEN", message: str = "Permission denied", details: Any = None):
        super().__init__(code, message, 403, details)


class ValidationAppError(AppError):
    def __init__(self, code: str = "VALIDATION_ERROR", message: str = "Validation failed", details: Any = None):
        super().__init__(code, message, 422, details)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message, "details": exc.details},
        )

    @app.exception_handler(HTTPException)
    async def http_error_handler(_: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": "HTTP_ERROR", "message": str(exc.detail), "details": None},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"code": "VALIDATION_ERROR", "message": "Request validation failed", "details": exc.errors()},
        )


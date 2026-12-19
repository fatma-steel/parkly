"""Structured logging helpers and request context."""

import json
import logging
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

from fastapi import Request

request_id: ContextVar[str] = ContextVar("request_id", default="-")


class JSONFormatter(logging.Formatter):
    """Format log records as one JSON object per line.

    Example::

        configure_logging("INFO")
        get_logger(__name__).info("service_started", port=8000)
    """

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id.get(),
        }
        extra = getattr(record, "structured", None)
        if isinstance(extra, dict):
            payload.update(extra)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


class StructuredLogger:
    """Small typed facade over :mod:`logging` accepting structured fields."""

    def __init__(self, logger: logging.Logger) -> None:
        self._logger = logger

    def _log(self, level: int, message: str, **fields: Any) -> None:
        self._logger.log(level, message, extra={"structured": fields})

    def debug(self, message: str, **fields: Any) -> None:
        self._log(logging.DEBUG, message, **fields)

    def info(self, message: str, **fields: Any) -> None:
        self._log(logging.INFO, message, **fields)

    def warning(self, message: str, **fields: Any) -> None:
        self._log(logging.WARNING, message, **fields)

    def error(self, message: str, **fields: Any) -> None:
        self._log(logging.ERROR, message, **fields)


def get_logger(name: str) -> StructuredLogger:
    """Return a structured logger.

    Example::

        logger = get_logger(__name__)
        logger.info("reservation_created", reservation_id="abc")
    """

    return StructuredLogger(logging.getLogger(name))


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))


async def request_id_middleware(request: Request, call_next):
    value = request.headers.get("x-request-id", str(uuid.uuid4()))
    token = request_id.set(value)
    try:
        response = await call_next(request)
        response.headers["x-request-id"] = value
        return response
    finally:
        request_id.reset(token)


async def audit_middleware(request: Request, call_next):
    response = await call_next(request)
    try:
        from .mongo import database

        await database.audit_logs.insert_one(
            {
                "request_id": request_id.get(),
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "created_at": datetime.now(timezone.utc),
            }
        )
    except Exception:
        get_logger(__name__).warning("audit_write_failed")
    return response


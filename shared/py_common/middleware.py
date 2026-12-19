"""FastAPI middleware shared by all services."""

import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from .logging import request_id


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Propagate or generate ``X-Request-ID`` for every request.

    Example::

        app.add_middleware(RequestIdMiddleware)
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        value = request.headers.get("x-request-id") or str(uuid.uuid4())
        token = request_id.set(value)
        try:
            response = await call_next(request)
            response.headers["x-request-id"] = value
            return response
        finally:
            request_id.reset(token)

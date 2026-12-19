from fastapi import Header

from py_common.auth import require_role
from py_common.config import settings
from py_common.db import SessionFactory
from py_common.errors import UnauthorizedError


async def db_session():
    async with SessionFactory() as session:
        yield session


operator_user = require_role("ADMIN", "OPERATOR")


async def require_internal_token(
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
) -> None:
    """Protect service-to-service fee calculation endpoints."""

    expected = settings.internal_token
    if x_internal_token != expected:
        raise UnauthorizedError("INVALID_INTERNAL_TOKEN", "Internal token geçersiz")


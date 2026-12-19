from fastapi import Header

from py_common.auth import require_role
from py_common.config import settings
from py_common.errors import UnauthorizedError


async def require_internal_token(
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
) -> None:
    if x_internal_token != settings.internal_token:
        raise UnauthorizedError("INVALID_INTERNAL_TOKEN", "Internal token geçersiz")


operator_user = require_role("ADMIN", "OPERATOR")

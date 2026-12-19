from fastapi import Header

from py_common.auth import require_role
from py_common.db import SessionFactory


async def db_session():
    async with SessionFactory() as session:
        yield session


async def idempotency_key(idempotency_key: str | None = Header(default=None)) -> str | None:
    return idempotency_key


operator_user = require_role("ADMIN", "OPERATOR")


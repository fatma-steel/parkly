from py_common.auth import require_role
from py_common.db import SessionFactory


async def db_session():
    async with SessionFactory() as session:
        yield session


operator_user = require_role("ADMIN", "OPERATOR")


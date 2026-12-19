"""Seed roles and the initial administrator account."""

from uuid import uuid4

from sqlalchemy import select

from py_common.db import SessionFactory
from py_common.security import hash_password
from services.auth_service.app.db.models import Role, User, UserRole


async def seed_auth_data() -> None:
    async with SessionFactory() as session:
        roles: dict[str, Role] = {}
        for code in ("ADMIN", "OPERATOR", "DRIVER"):
            role = await session.scalar(select(Role).where(Role.code == code))
            if role is None:
                role = Role(id=str(uuid4()), code=code)
                session.add(role)
                await session.flush()
            roles[code] = role

        admin = await session.scalar(select(User).where(User.email == "admin@example.com"))
        if admin is None:
            admin = User(
                id=str(uuid4()),
                email="admin@example.com",
                phone=None,
                password_hash=hash_password("Admin123!"),
                full_name="System Admin",
                is_active=True,
            )
            session.add(admin)
            await session.flush()

        assignment = await session.scalar(
            select(UserRole).where(UserRole.user_id == admin.id, UserRole.role_id == roles["ADMIN"].id)
        )
        if assignment is None:
            session.add(UserRole(user_id=admin.id, role_id=roles["ADMIN"].id))
        await session.commit()


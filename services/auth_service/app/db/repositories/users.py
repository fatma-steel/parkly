"""PostgreSQL repository for users, roles and refresh tokens."""

from datetime import datetime
from types import SimpleNamespace
from typing import Protocol
from uuid import uuid4

from sqlalchemy import select

from py_common.db import SessionFactory
from py_common.errors import ConflictError, NotFoundError
from services.auth_service.app.db.models import RefreshToken, Role, User, UserRole
from services.auth_service.app.schemas.auth import RegisterRequest, UserRecord


class AuthRepositoryProtocol(Protocol):
    async def by_email(self, email: str) -> UserRecord | None: ...
    async def by_id(self, user_id: str) -> UserRecord | None: ...
    async def create_user(self, data: RegisterRequest, password_hash: str) -> UserRecord: ...
    async def create_refresh_token(self, user_id: str, token_hash: str, expires_at: datetime) -> RefreshToken: ...
    async def refresh_by_hash(self, token_hash: str) -> RefreshToken | None: ...
    async def revoke_refresh_token(self, token_hash: str) -> bool: ...
    async def assign_role(self, user_id: str, role_code: str) -> UserRecord: ...
    async def list_users(self) -> list[UserRecord]: ...


class UserRepository:
    """Async SQLAlchemy repository scoped to the ``auth`` schema."""

    async def _record(self, session, user: User) -> UserRecord:
        role_codes = list(
            await session.scalars(
                select(Role.code)
                .join(UserRole, UserRole.role_id == Role.id)
                .where(UserRole.user_id == user.id)
                .order_by(Role.code)
            )
        )
        return UserRecord(
            id=user.id,
            email=user.email,
            phone=user.phone,
            full_name=user.full_name,
            is_active=user.is_active,
            created_at=user.created_at,
            roles=role_codes,
            password_hash=user.password_hash,
        )

    async def by_email(self, email: str) -> UserRecord | None:
        async with SessionFactory() as session:
            user = await session.scalar(select(User).where(User.email == email.lower().strip()))
            return await self._record(session, user) if user else None

    async def by_id(self, user_id: str) -> UserRecord | None:
        async with SessionFactory() as session:
            user = await session.get(User, user_id)
            return await self._record(session, user) if user else None

    async def create_user(self, data: RegisterRequest, password_hash: str) -> UserRecord:
        async with SessionFactory() as session:
            existing = await session.scalar(select(User.id).where(User.email == str(data.email).lower().strip()))
            if existing:
                raise ConflictError("EMAIL_EXISTS", "E-posta zaten kayıtlı")
            driver = await session.scalar(select(Role).where(Role.code == "DRIVER"))
            if not driver:
                raise NotFoundError("ROLE_NOT_SEEDED", "DRIVER rolü bulunamadı")
            user = User(
                id=str(uuid4()),
                email=str(data.email).lower().strip(),
                phone=data.phone,
                full_name=data.full_name,
                password_hash=password_hash,
                is_active=True,
            )
            session.add(user)
            await session.flush()
            session.add(UserRole(user_id=user.id, role_id=driver.id))
            await session.commit()
            return await self._record(session, user)

    async def create_refresh_token(self, user_id: str, token_hash: str, expires_at: datetime) -> RefreshToken:
        async with SessionFactory() as session:
            record = RefreshToken(
                id=str(uuid4()),
                user_id=user_id,
                token_hash=token_hash,
                expires_at=expires_at,
                revoked=False,
            )
            session.add(record)
            await session.commit()
            return record

    async def refresh_by_hash(self, token_hash: str) -> RefreshToken | None:
        async with SessionFactory() as session:
            return await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    async def revoke_refresh_token(self, token_hash: str) -> bool:
        async with SessionFactory() as session:
            record = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
            if not record:
                return False
            record.revoked = True
            await session.commit()
            return True

    async def assign_role(self, user_id: str, role_code: str) -> UserRecord:
        async with SessionFactory() as session:
            user = await session.get(User, user_id)
            if not user:
                raise NotFoundError("USER_NOT_FOUND", "Kullanıcı bulunamadı")
            role = await session.scalar(select(Role).where(Role.code == role_code.upper()))
            if not role:
                raise NotFoundError("ROLE_NOT_FOUND", "Rol bulunamadı")
            existing = await session.scalar(
                select(UserRole).where(UserRole.user_id == user_id, UserRole.role_id == role.id)
            )
            if not existing:
                session.add(UserRole(user_id=user_id, role_id=role.id))
                await session.commit()
            return await self._record(session, user)

    async def list_users(self) -> list[UserRecord]:
        async with SessionFactory() as session:
            users = list((await session.scalars(select(User).order_by(User.created_at))).all())
            return [await self._record(session, user) for user in users]


class InMemoryAuthRepository:
    """Deterministic repository for unit tests and local route smoke tests."""

    def __init__(self) -> None:
        self.users: dict[str, UserRecord] = {}
        self.refresh_tokens: dict[str, SimpleNamespace] = {}
        self.roles = {"ADMIN", "OPERATOR", "DRIVER"}

    async def by_email(self, email: str) -> UserRecord | None:
        return next((u for u in self.users.values() if u.email.lower() == email.lower()), None)

    async def by_id(self, user_id: str) -> UserRecord | None:
        return self.users.get(user_id)

    async def create_user(self, data: RegisterRequest, password_hash: str) -> UserRecord:
        if await self.by_email(str(data.email)):
            raise ConflictError("EMAIL_EXISTS", "E-posta zaten kayıtlı")
        from datetime import datetime, timezone

        record = UserRecord(
            id=str(uuid4()),
            email=str(data.email).lower(),
            phone=data.phone,
            full_name=data.full_name,
            password_hash=password_hash,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            roles=["DRIVER"],
        )
        self.users[record.id] = record
        return record

    async def create_refresh_token(self, user_id: str, token_hash: str, expires_at: datetime):
        record = SimpleNamespace(id=str(uuid4()), user_id=user_id, token_hash=token_hash, expires_at=expires_at, revoked=False)
        self.refresh_tokens[token_hash] = record
        return record

    async def refresh_by_hash(self, token_hash: str):
        return self.refresh_tokens.get(token_hash)

    async def revoke_refresh_token(self, token_hash: str) -> bool:
        record = self.refresh_tokens.get(token_hash)
        if not record:
            return False
        record.revoked = True
        return True

    async def assign_role(self, user_id: str, role_code: str) -> UserRecord:
        user = self.users.get(user_id)
        if not user:
            raise NotFoundError("USER_NOT_FOUND", "Kullanıcı bulunamadı")
        if role_code.upper() not in self.roles:
            raise NotFoundError("ROLE_NOT_FOUND", "Rol bulunamadı")
        if role_code.upper() not in user.roles:
            user.roles.append(role_code.upper())
        return user

    async def list_users(self) -> list[UserRecord]:
        return list(self.users.values())

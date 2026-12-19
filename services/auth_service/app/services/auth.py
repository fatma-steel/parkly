"""Authentication business rules and token lifecycle."""

from datetime import datetime, timedelta, timezone
import hashlib

from py_common.auth import create_access_token, decode_token
from py_common.config import BaseServiceSettings, settings
from py_common.errors import UnauthorizedError
from py_common.security import hash_password, verify_password
from services.auth_service.app.db.repositories.users import AuthRepositoryProtocol
from services.auth_service.app.schemas.auth import (
    LoginRequest,
    LogoutResponse,
    RefreshRequest,
    RegisterRequest,
    RoleAssignRequest,
    TokenResponse,
    UserResponse,
)


class AuthService:
    def __init__(self, repo: AuthRepositoryProtocol, service_settings: BaseServiceSettings = settings) -> None:
        self.repo = repo
        self.settings = service_settings
        self.refresh_days = 30

    async def register(self, data: RegisterRequest) -> UserResponse:
        """Create an active user and assign the DRIVER role."""

        return await self.repo.create_user(data, hash_password(data.password))

    async def login(self, data: LoginRequest) -> TokenResponse:
        user = await self.repo.by_email(str(data.email))
        if not user or not user.is_active or not verify_password(data.password, user.password_hash):
            raise UnauthorizedError("INVALID_CREDENTIALS", "E-posta veya parola hatalı")
        return await self._issue_tokens(user)

    async def refresh(self, data: RefreshRequest) -> TokenResponse:
        try:
            claims = decode_token(data.refresh_token, settings=self.settings)
        except Exception as exc:
            raise UnauthorizedError("INVALID_REFRESH_TOKEN", "Refresh token geçersiz") from exc
        if claims.get("token_type") != "refresh" or not claims.get("sub"):
            raise UnauthorizedError("INVALID_REFRESH_TOKEN", "Refresh token geçersiz")
        token_hash = self._hash_token(data.refresh_token)
        stored = await self.repo.refresh_by_hash(token_hash)
        now = datetime.now(timezone.utc)
        if not stored or stored.revoked or stored.expires_at <= now:
            raise UnauthorizedError("REFRESH_REVOKED", "Refresh token iptal edilmiş veya süresi dolmuş")
        user = await self.repo.by_id(str(claims["sub"]))
        if not user or not user.is_active:
            raise UnauthorizedError("USER_INACTIVE", "Kullanıcı aktif değil")
        await self.repo.revoke_refresh_token(token_hash)
        return await self._issue_tokens(user)

    async def logout(self, data: RefreshRequest) -> LogoutResponse:
        revoked = await self.repo.revoke_refresh_token(self._hash_token(data.refresh_token))
        return LogoutResponse(revoked=revoked)

    async def me(self, user_id: str) -> UserResponse:
        user = await self.repo.by_id(user_id)
        if not user:
            raise UnauthorizedError("USER_NOT_FOUND", "Kullanıcı bulunamadı")
        return user

    async def assign_role(self, user_id: str, data: RoleAssignRequest) -> UserResponse:
        return await self.repo.assign_role(user_id, data.role_code)

    async def list_users(self) -> list[UserResponse]:
        return await self.repo.list_users()

    async def _issue_tokens(self, user) -> TokenResponse:
        access_token = create_access_token(
            user.id,
            user.roles,
            settings=self.settings,
            expires_minutes=self.settings.access_token_min,
            token_type="access",
        )
        expires_at = datetime.now(timezone.utc) + timedelta(days=self.refresh_days)
        refresh_token = create_access_token(
            user.id,
            user.roles,
            settings=self.settings,
            expires_minutes=self.refresh_days * 24 * 60,
            token_type="refresh",
        )
        await self.repo.create_refresh_token(user.id, self._hash_token(refresh_token), expires_at)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

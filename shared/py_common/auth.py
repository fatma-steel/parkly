"""JWT creation and FastAPI authentication dependencies."""

from datetime import datetime, timedelta, timezone
from typing import Any, Callable
import uuid

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from .config import BaseServiceSettings, settings
from .errors import ForbiddenError, UnauthorizedError

bearer = HTTPBearer(auto_error=False)


class CurrentUser(BaseModel):
    """Authenticated principal exposed to route dependencies."""

    id: str = Field(min_length=1)
    roles: list[str] = Field(default_factory=list)


def create_access_token(
    user_id: str | dict[str, Any],
    roles: list[str] | None = None,
    *,
    settings: BaseServiceSettings = settings,
    expires_minutes: int | None = None,
    **claims: Any,
) -> str:
    """Create a signed access token.

    Example::

        token = create_access_token("user-123", ["DRIVER"])
    """

    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = dict(user_id) if isinstance(user_id, dict) else {"sub": user_id}
    payload.setdefault("sub", payload.get("id"))
    payload["roles"] = roles if roles is not None else payload.get("roles", [])
    payload.update(claims)
    payload.update({"iat": now, "exp": now + timedelta(minutes=expires_minutes or settings.access_token_min)})
    payload.setdefault("jti", uuid.uuid4().hex)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_alg)


def decode_token(token: str, *, settings: BaseServiceSettings = settings) -> dict[str, Any]:
    """Decode and validate a JWT, raising the original PyJWT error on failure."""

    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_alg])


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> CurrentUser:
    """FastAPI dependency returning the current user.

    Example::

        @router.get("/me")
        async def me(user: CurrentUser = Depends(get_current_user)):
            return {"id": user.id}
    """

    if credentials is None:
        raise UnauthorizedError(message="Bearer token required")
    try:
        claims = decode_token(credentials.credentials)
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError(message="Invalid or expired token") from exc
    if claims.get("token_type") == "refresh":
        raise UnauthorizedError(message="Refresh token cannot authenticate API requests")
    user_id = claims.get("sub") or claims.get("id")
    if not user_id:
        raise UnauthorizedError(message="Token subject is missing")
    roles = claims.get("roles", [])
    if isinstance(roles, str):
        roles = [roles]
    return CurrentUser(id=str(user_id), roles=[str(role) for role in roles])


async def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> dict[str, Any]:
    """Legacy claims dependency retained for existing service modules."""

    if credentials is None:
        raise UnauthorizedError(message="Bearer token required")
    try:
        return decode_token(credentials.credentials)
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError(message="Invalid or expired token") from exc


def require_role(*roles: str) -> Callable[..., Any]:
    """Build a dependency requiring at least one of ``roles``.

    Example::

        operator_only = require_role("ADMIN", "OPERATOR")
        @router.post("/lots", dependencies=[Depends(operator_only)])
        async def create_lot(...): ...
    """

    async def dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if roles and not set(user.roles).intersection(roles):
            raise ForbiddenError(message="Insufficient role")
        return user

    return dependency


encode_token = create_access_token


"""Backward-compatible security exports."""

from passlib.context import CryptContext

from .auth import create_access_token, decode_token

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_context.verify(password, password_hash)


def encode_token(subject: str, *, roles: list[str] | None = None, expires_in_seconds: int = 3600) -> str:
    """Compatibility wrapper around :func:`py_common.auth.create_access_token`."""

    return create_access_token(subject, roles, expires_minutes=max(1, expires_in_seconds // 60))

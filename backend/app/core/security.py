from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import Settings, get_settings

password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash a plaintext password with Argon2id."""

    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""

    try:
        return password_hasher.verify(password_hash, password)
    except (InvalidHashError, VerificationError, VerifyMismatchError):
        return False


def create_access_token(subject: UUID, settings: Settings | None = None) -> str:
    """Create a signed JWT access token for a user."""

    active_settings = settings or get_settings()
    expires_at = datetime.now(UTC) + timedelta(
        minutes=active_settings.jwt_access_token_expire_minutes
    )
    payload = {"sub": str(subject), "exp": expires_at}
    return jwt.encode(
        payload,
        active_settings.jwt_secret_key,
        algorithm=active_settings.jwt_algorithm,
    )


def decode_access_token(token: str, settings: Settings | None = None) -> UUID:
    """Decode and validate a JWT, returning its user subject."""

    active_settings = settings or get_settings()
    payload = jwt.decode(
        token,
        active_settings.jwt_secret_key,
        algorithms=[active_settings.jwt_algorithm],
    )
    subject = payload.get("sub")
    if not isinstance(subject, str):
        raise jwt.InvalidTokenError("Token subject is missing")
    return UUID(subject)

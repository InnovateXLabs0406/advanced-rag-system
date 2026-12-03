from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.modules.auth.models import User
from app.modules.auth.schemas import RegisterRequest


class UserAlreadyExistsError(Exception):
    """Raised when a registration email is already in use."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials cannot be verified."""


async def register_user(session: AsyncSession, request: RegisterRequest) -> User:
    """Create a user with a securely hashed password."""

    normalized_email = str(request.email).lower()
    existing_user = await session.scalar(select(User).where(User.email == normalized_email))
    if existing_user is not None:
        raise UserAlreadyExistsError

    user = User(email=normalized_email, password_hash=hash_password(request.password))
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise UserAlreadyExistsError from None
    await session.refresh(user)
    return user


async def authenticate_user(session: AsyncSession, email: str, password: str) -> User:
    """Verify credentials and return the active user."""

    user = await session.scalar(select(User).where(User.email == email.lower()))
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError
    return user

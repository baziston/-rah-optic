"""Reusable FastAPI dependencies: current user, permissions, guards.

The bearer token is validated against the `auth_sessions` table on every request,
so a revoked or expired session is rejected immediately.
"""

from datetime import datetime, timezone
from typing import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.permissions import Permission, missing_permissions
from backend.app.core.security import hash_token
from backend.app.db.session import get_db
from backend.app.models.auth_session import AuthSession
from backend.app.models.user import User

bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="Bearer",
    description="توکن دسترسی دریافتی از /auth/login",
)

CREDENTIALS_ERROR_DETAIL = "ورود لازم است یا نشست شما منقضی شده است."
FORBIDDEN_DETAIL = "دسترسی لازم برای این عملیات وجود ندارد."


def unauthorized_exception() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=CREDENTIALS_ERROR_DETAIL,
        headers={"WWW-Authenticate": "Bearer"},
    )


def forbidden_exception(detail: str = FORBIDDEN_DETAIL) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=detail,
    )


def _as_aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value


def load_session(
    db: Session,
    credentials: HTTPAuthorizationCredentials | None,
) -> AuthSession | None:
    """Return the live session for the presented token, or None."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None

    token = (credentials.credentials or "").strip()

    if not token:
        return None

    session = db.scalar(
        select(AuthSession).where(AuthSession.token_hash == hash_token(token))
    )

    if session is None or session.revoked_at is not None:
        return None

    if _as_aware(session.expires_at) <= datetime.now(timezone.utc):
        return None

    return session


def get_current_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthSession:
    session = load_session(db, credentials)

    if session is None:
        raise unauthorized_exception()

    return session


def get_current_user(
    session: AuthSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> User:
    user = db.get(User, session.user_id)

    if user is None or not user.is_active:
        raise unauthorized_exception()

    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """For public endpoints that show more to signed-in staff."""
    session = load_session(db, credentials)

    if session is None:
        return None

    user = db.get(User, session.user_id)

    if user is None or not user.is_active:
        return None

    return user


def require_permissions(*required: Permission) -> Callable[..., User]:
    """Build a dependency that requires every listed permission."""

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        missing = missing_permissions(current_user, *required)

        if missing:
            raise forbidden_exception()

        return current_user

    return dependency


def require_superuser() -> Callable[..., User]:
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if not current_user.is_superuser:
            raise forbidden_exception("این عملیات فقط برای مدیر اصلی مجاز است.")

        return current_user

    return dependency

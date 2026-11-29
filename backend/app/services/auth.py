"""Authentication and account services.

Business rules live here so the API layer stays thin: routers validate input,
call a service, and serialise the result.
"""

import re
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.permissions import CUSTOMER_ROLE_NAME
from backend.app.core.security import (
    generate_token,
    hash_password,
    hash_token,
    verify_password,
)
from backend.app.models.auth_session import AuthSession
from backend.app.models.role import Role
from backend.app.models.user import User
from backend.app.schemas.auth import RegisterRequest

settings = get_settings()

# Used to spend the same amount of time on a login attempt for an unknown
# account, so response timing does not reveal which accounts exist.
_DUMMY_PASSWORD_HASH = hash_password("rah-optic-timing-equaliser")

DIGIT_TRANSLATION = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)

MOBILE_PATTERN = re.compile(r"^09\d{9}$")


def normalize_phone(value: str) -> str:
    """Return a `09xxxxxxxxx` mobile number, or raise 422."""
    cleaned = value.translate(DIGIT_TRANSLATION)
    cleaned = re.sub(r"[^\d+]", "", cleaned)

    if cleaned.startswith("+98"):
        cleaned = "0" + cleaned[3:]
    elif cleaned.startswith("0098"):
        cleaned = "0" + cleaned[4:]
    elif cleaned.startswith("98") and len(cleaned) == 12:
        cleaned = "0" + cleaned[2:]

    if not MOBILE_PATTERN.fullmatch(cleaned):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="شماره موبایل معتبر نیست. نمونه درست: ۰۹۱۲۱۲۳۴۵۶۷",
        )

    return cleaned


def normalize_email(value: str | None) -> str | None:
    if value is None:
        return None

    cleaned = value.strip().lower()

    return cleaned or None


def get_role_by_name(db: Session, name: str) -> Role | None:
    return db.scalar(select(Role).where(Role.name == name))


def require_role(db: Session, name: str) -> Role:
    role = get_role_by_name(db, name)

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="نقش پیش‌فرض در پایگاه داده یافت نشد. مهاجرت‌ها را اجرا کنید.",
        )

    return role


def find_user_by_identifier(db: Session, identifier: str) -> User | None:
    """Look an account up by email or mobile number."""
    candidate = identifier.strip()

    if not candidate:
        return None

    email = normalize_email(candidate)

    if email and "@" in email:
        return db.scalar(select(User).where(User.email == email))

    try:
        phone = normalize_phone(candidate)
    except HTTPException:
        phone = None

    if phone:
        found = db.scalar(select(User).where(User.phone == phone))

        if found is not None:
            return found

    if email:
        return db.scalar(select(User).where(User.email == email))

    return None


def authenticate(db: Session, identifier: str, password: str) -> User | None:
    """Return the user for valid credentials, else None.

    A wrong password, an unknown account and a deactivated account all return
    None so the caller can answer with one generic message.
    """
    user = find_user_by_identifier(db, identifier)

    if user is None:
        verify_password(password, _DUMMY_PASSWORD_HASH)

        return None

    if not verify_password(password, user.hashed_password):
        return None

    if not user.is_active:
        return None

    return user


def ensure_contact_is_free(
    db: Session,
    email: str | None,
    phone: str | None,
    exclude_user_id: Any | None = None,
) -> None:
    if email:
        statement = select(User).where(User.email == email)

        if exclude_user_id is not None:
            statement = statement.where(User.id != exclude_user_id)

        if db.scalar(statement):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="این ایمیل قبلاً ثبت شده است.",
            )

    if phone:
        statement = select(User).where(User.phone == phone)

        if exclude_user_id is not None:
            statement = statement.where(User.id != exclude_user_id)

        if db.scalar(statement):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="این شماره موبایل قبلاً ثبت شده است.",
            )


def register_customer(db: Session, payload: RegisterRequest) -> User:
    email = normalize_email(payload.email)
    phone = normalize_phone(payload.phone) if payload.phone else None

    ensure_contact_is_free(db, email, phone)

    role = require_role(db, CUSTOMER_ROLE_NAME)

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        phone=phone,
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        is_active=True,
        is_verified=False,
        is_superuser=False,
    )

    db.add(user)
    db.flush()

    return user


def create_session(
    db: Session,
    user: User,
    *,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[str, AuthSession]:
    """Issue a new access token. The raw token is only ever returned here."""
    token = generate_token()

    session = AuthSession(
        user_id=user.id,
        token_hash=hash_token(token),
        user_agent=user_agent[:300] if user_agent else None,
        ip_address=ip_address[:60] if ip_address else None,
        expires_at=datetime.now(timezone.utc)
        + timedelta(hours=settings.ACCESS_TOKEN_TTL_HOURS),
    )

    db.add(session)
    db.flush()

    return token, session


def revoke_session(db: Session, raw_token: str) -> bool:
    session = db.scalar(
        select(AuthSession).where(AuthSession.token_hash == hash_token(raw_token))
    )

    if session is None or session.revoked_at is not None:
        return False

    session.revoked_at = datetime.now(timezone.utc)

    return True


def revoke_all_sessions(
    db: Session,
    user_id: Any,
    *,
    keep_token: str | None = None,
) -> int:
    keep_hash = hash_token(keep_token) if keep_token else None
    now = datetime.now(timezone.utc)

    sessions = db.scalars(
        select(AuthSession).where(
            AuthSession.user_id == user_id,
            AuthSession.revoked_at.is_(None),
        )
    ).all()

    revoked = 0

    for session in sessions:
        if keep_hash is not None and session.token_hash == keep_hash:
            continue

        session.revoked_at = now
        revoked += 1

    return revoked


def change_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
) -> None:
    if not verify_password(current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="گذرواژه فعلی نادرست است.",
        )

    if verify_password(new_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="گذرواژه جدید باید با گذرواژه فعلی متفاوت باشد.",
        )

    user.hashed_password = hash_password(new_password)


def set_password(user: User, password: str) -> None:
    user.hashed_password = hash_password(password)


def deactivate(db: Session, user: User) -> None:
    user.is_active = False
    revoke_all_sessions(db, user.id)

"""Authentication endpoints: register, login, logout, profile, sessions."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core import deps
from backend.app.core.config import get_settings
from backend.app.core.http import client_ip, user_agent
from backend.app.core.ratelimit import SlidingWindowLimiter
from backend.app.core.security import hash_token
from backend.app.db.session import get_db
from backend.app.models.auth_session import AuthSession
from backend.app.models.user import User
from backend.app.schemas.auth import (
    AuthTokenRead,
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    SessionRead,
)
from backend.app.schemas.user import ProfileUpdate, UserRead
from backend.app.services import audit
from backend.app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])

settings = get_settings()

# Brute-force protection. Per-process only; see core/ratelimit.py.
login_ip_limiter = SlidingWindowLimiter(
    limit=settings.LOGIN_MAX_ATTEMPTS * 4,
    window_seconds=settings.LOGIN_WINDOW_SECONDS,
)
login_account_limiter = SlidingWindowLimiter(
    limit=settings.LOGIN_MAX_ATTEMPTS,
    window_seconds=settings.LOGIN_WINDOW_SECONDS,
)


def _token_response(token: str, session: AuthSession, user: User) -> AuthTokenRead:
    return AuthTokenRead(
        access_token=token,
        expires_at=session.expires_at,
        user=UserRead.model_validate(user),
    )


@router.post(
    "/register",
    response_model=AuthTokenRead,
    status_code=status.HTTP_201_CREATED,
    summary="ثبت‌نام مشتری",
)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthTokenRead:
    user = auth_service.register_customer(db, payload)

    token, session = auth_service.create_session(
        db,
        user,
        user_agent=user_agent(request),
        ip_address=client_ip(request),
    )

    audit.record(db, action="auth.register", user=user, request=request)

    db.commit()
    db.refresh(user)

    return _token_response(token, session, user)


@router.post(
    "/login",
    response_model=AuthTokenRead,
    summary="ورود با ایمیل یا شماره موبایل",
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthTokenRead:
    ip_key = f"ip:{client_ip(request) or 'unknown'}"
    account_key = f"account:{payload.identifier.strip().lower()}"

    if not login_ip_limiter.allow(ip_key) or not login_account_limiter.allow(account_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="تعداد تلاش‌های ورود بیش از حد مجاز است. چند دقیقه بعد دوباره تلاش کنید.",
        )

    user = auth_service.authenticate(db, payload.identifier, payload.password)

    if user is None:
        audit.record(
            db,
            action="auth.login_failed",
            request=request,
            details={"identifier": payload.identifier.strip()[:120]},
        )
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="نام کاربری یا گذرواژه نادرست است.",
        )

    login_account_limiter.reset(account_key)

    user.last_login_at = datetime.now(timezone.utc)

    token, session = auth_service.create_session(
        db,
        user,
        user_agent=user_agent(request),
        ip_address=client_ip(request),
    )

    audit.record(db, action="auth.login", user=user, request=request)

    db.commit()
    db.refresh(user)

    return _token_response(token, session, user)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="خروج از حساب و ابطال نشست جاری",
)
def logout(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(deps.bearer_scheme),
    current_user: User = Depends(deps.get_current_user),
    db: Session = Depends(get_db),
) -> None:
    if credentials is not None:
        auth_service.revoke_session(db, credentials.credentials)

    audit.record(db, action="auth.logout", user=current_user, request=request)

    db.commit()


@router.get(
    "/me",
    response_model=UserRead,
    summary="اطلاعات حساب کاربری جاری",
)
def read_me(current_user: User = Depends(deps.get_current_user)) -> User:
    return current_user


@router.patch(
    "/me",
    response_model=UserRead,
    summary="ویرایش پروفایل خود",
)
def update_me(
    payload: ProfileUpdate,
    request: Request,
    current_user: User = Depends(deps.get_current_user),
    db: Session = Depends(get_db),
) -> User:
    update_data = payload.model_dump(exclude_unset=True)

    if "full_name" in update_data and update_data["full_name"]:
        current_user.full_name = update_data["full_name"].strip()

    if "email" in update_data:
        email = auth_service.normalize_email(update_data["email"])

        if email != current_user.email:
            auth_service.ensure_contact_is_free(
                db,
                email,
                None,
                exclude_user_id=current_user.id,
            )

        current_user.email = email

    audit.record(
        db,
        action="auth.profile_updated",
        user=current_user,
        request=request,
    )

    db.commit()
    db.refresh(current_user)

    return current_user


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="تغییر گذرواژه",
)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(deps.bearer_scheme),
    current_user: User = Depends(deps.get_current_user),
    db: Session = Depends(get_db),
) -> None:
    auth_service.change_password(
        db,
        current_user,
        payload.current_password,
        payload.new_password,
    )

    # Every other device is signed out; the current session stays valid.
    auth_service.revoke_all_sessions(
        db,
        current_user.id,
        keep_token=credentials.credentials if credentials else None,
    )

    audit.record(db, action="auth.password_changed", user=current_user, request=request)

    db.commit()


@router.get(
    "/sessions",
    response_model=list[SessionRead],
    summary="نشست‌های فعال حساب",
)
def list_sessions(
    credentials: HTTPAuthorizationCredentials | None = Depends(deps.bearer_scheme),
    current_user: User = Depends(deps.get_current_user),
    db: Session = Depends(get_db),
) -> list[SessionRead]:
    now = datetime.now(timezone.utc)

    rows = db.scalars(
        select(AuthSession)
        .where(
            AuthSession.user_id == current_user.id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        )
        .order_by(AuthSession.created_at.desc())
    ).all()

    current_hash = hash_token(credentials.credentials) if credentials else None
    result: list[SessionRead] = []

    for row in rows:
        item = SessionRead.model_validate(row)
        item.is_current = current_hash is not None and row.token_hash == current_hash
        result.append(item)

    return result

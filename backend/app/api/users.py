"""Panel user management. Every route requires a panel permission."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.app.core.deps import require_permissions
from backend.app.core.pagination import (
    PageParams,
    build_page,
    like_pattern,
    page_params,
    paginate,
)
from backend.app.core.permissions import Permission
from backend.app.core.security import hash_password
from backend.app.db.session import get_db
from backend.app.models.role import Role
from backend.app.models.user import User
from backend.app.schemas.common import Page
from backend.app.schemas.user import UserCreate, UserRead, UserUpdate
from backend.app.services import audit
from backend.app.services import auth as auth_service

router = APIRouter(prefix="/admin/users", tags=["Admin · Users"])

PROTECTED_USER_DETAIL = "ویرایش یا حذف مدیر اصلی فقط توسط خود او مجاز است."


def _get_user_or_404(db: Session, user_id: uuid.UUID) -> User:
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="کاربر یافت نشد.",
        )

    return user


def _guard_superuser_target(current_user: User, target: User) -> None:
    if target.is_superuser and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=PROTECTED_USER_DETAIL,
        )


@router.get(
    "",
    response_model=Page[UserRead],
    summary="فهرست کاربران پنل",
)
def list_users(
    params: PageParams = Depends(page_params),
    q: str | None = Query(default=None, max_length=120, description="جست‌وجو در نام، ایمیل و موبایل"),
    role_id: uuid.UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    current_user: User = Depends(require_permissions(Permission.USERS_READ)),
    db: Session = Depends(get_db),
):
    statement = select(User)

    if q and q.strip():
        pattern = like_pattern(q.strip())
        statement = statement.where(
            or_(
                User.full_name.ilike(pattern, escape="\\"),
                User.email.ilike(pattern, escape="\\"),
                User.phone.ilike(pattern, escape="\\"),
            )
        )

    if role_id is not None:
        statement = statement.where(User.role_id == role_id)

    if is_active is not None:
        statement = statement.where(User.is_active.is_(is_active))

    statement = statement.order_by(User.created_at.desc())

    items, total = paginate(db, statement, params)

    return build_page(items, total, params, UserRead)


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="ایجاد کاربر پنل",
)
def create_user(
    payload: UserCreate,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.USERS_WRITE)),
    db: Session = Depends(get_db),
) -> User:
    if payload.is_superuser and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="فقط مدیر اصلی می‌تواند کاربر با دسترسی کامل ایجاد کند.",
        )

    role = db.get(Role, payload.role_id)

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="نقش انتخاب‌شده یافت نشد.",
        )

    email = auth_service.normalize_email(payload.email)
    phone = auth_service.normalize_phone(payload.phone) if payload.phone else None

    auth_service.ensure_contact_is_free(db, email, phone)

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        phone=phone,
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        is_active=payload.is_active,
        is_verified=payload.is_verified,
        is_superuser=payload.is_superuser,
    )

    db.add(user)
    db.flush()

    audit.record(
        db,
        action="admin.user_created",
        user=current_user,
        entity_type="user",
        entity_id=user.id,
        details={"role": role.name},
        request=request,
    )

    db.commit()
    db.refresh(user)

    return user


@router.get(
    "/{user_id}",
    response_model=UserRead,
    summary="جزئیات یک کاربر",
)
def get_user(
    user_id: uuid.UUID,
    current_user: User = Depends(require_permissions(Permission.USERS_READ)),
    db: Session = Depends(get_db),
) -> User:
    return _get_user_or_404(db, user_id)


@router.patch(
    "/{user_id}",
    response_model=UserRead,
    summary="ویرایش کاربر",
)
def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.USERS_WRITE)),
    db: Session = Depends(get_db),
) -> User:
    target = _get_user_or_404(db, user_id)

    _guard_superuser_target(current_user, target)

    update_data = payload.model_dump(exclude_unset=True)

    if update_data.get("is_superuser") and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="فقط مدیر اصلی می‌تواند دسترسی کامل اعطا کند.",
        )

    if target.id == current_user.id and update_data.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="نمی‌توانید حساب خودتان را غیرفعال کنید.",
        )

    if update_data.get("role_id") is not None:
        role = db.get(Role, update_data["role_id"])

        if role is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="نقش انتخاب‌شده یافت نشد.",
            )

        target.role_id = role.id

    email = target.email
    phone = target.phone

    if "email" in update_data:
        email = auth_service.normalize_email(update_data["email"])

    if "phone" in update_data:
        phone = auth_service.normalize_phone(update_data["phone"]) if update_data["phone"] else None

    if not email and not phone:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="حداقل یکی از ایمیل یا شماره موبایل لازم است.",
        )

    auth_service.ensure_contact_is_free(db, email, phone, exclude_user_id=target.id)

    target.email = email
    target.phone = phone

    for field in ("full_name", "is_active", "is_verified", "is_superuser"):
        if field in update_data and update_data[field] is not None:
            setattr(target, field, update_data[field])

    if update_data.get("password"):
        auth_service.set_password(target, update_data["password"])
        auth_service.revoke_all_sessions(db, target.id)

    if update_data.get("is_active") is False:
        auth_service.revoke_all_sessions(db, target.id)

    audit.record(
        db,
        action="admin.user_updated",
        user=current_user,
        entity_type="user",
        entity_id=target.id,
        details={"fields": sorted(update_data.keys())},
        request=request,
    )

    db.commit()
    db.refresh(target)

    return target


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="حذف کاربر",
)
def delete_user(
    user_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.USERS_WRITE)),
    db: Session = Depends(get_db),
) -> None:
    target = _get_user_or_404(db, user_id)

    if target.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="نمی‌توانید حساب خودتان را حذف کنید.",
        )

    _guard_superuser_target(current_user, target)

    audit.record(
        db,
        action="admin.user_deleted",
        user=current_user,
        entity_type="user",
        entity_id=target.id,
        details={"email": target.email, "phone": target.phone},
        request=request,
    )

    db.delete(target)
    db.commit()

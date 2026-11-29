"""Role and permission management for the panel."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.deps import require_permissions
from backend.app.core.permissions import (
    ALL_PERMISSIONS,
    PERMISSION_LABELS,
    Permission,
    normalize_permissions,
)
from backend.app.db.session import get_db
from backend.app.models.role import Role
from backend.app.models.user import User
from backend.app.schemas.role import (
    PermissionRead,
    RoleCreate,
    RoleRead,
    RoleUpdate,
)
from backend.app.services import audit

router = APIRouter(prefix="/admin/roles", tags=["Admin · Roles"])
catalog_router = APIRouter(prefix="/admin", tags=["Admin · Roles"])


def _get_role_or_404(db: Session, role_id: uuid.UUID) -> Role:
    role = db.get(Role, role_id)

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="نقش یافت نشد.",
        )

    return role


def _validated_permissions(values: list[str]) -> list[str]:
    try:
        return normalize_permissions(values)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="کد دسترسی ناشناخته در فهرست مجوزها وجود دارد.",
        )


@catalog_router.get(
    "/permissions",
    response_model=list[PermissionRead],
    summary="فهرست همه کدهای دسترسی",
)
def list_permissions(
    current_user: User = Depends(require_permissions(Permission.ROLES_READ)),
) -> list[PermissionRead]:
    return [
        PermissionRead(code=code, label=PERMISSION_LABELS.get(code, code))
        for code in ALL_PERMISSIONS
    ]


@router.get(
    "",
    response_model=list[RoleRead],
    summary="فهرست نقش‌ها",
)
def list_roles(
    current_user: User = Depends(require_permissions(Permission.ROLES_READ)),
    db: Session = Depends(get_db),
) -> list[Role]:
    return list(db.scalars(select(Role).order_by(Role.is_system.desc(), Role.name)).all())


@router.post(
    "",
    response_model=RoleRead,
    status_code=status.HTTP_201_CREATED,
    summary="ایجاد نقش",
)
def create_role(
    payload: RoleCreate,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.ROLES_WRITE)),
    db: Session = Depends(get_db),
) -> Role:
    if db.scalar(select(Role).where(Role.name == payload.name)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="نقشی با این شناسه از قبل وجود دارد.",
        )

    role = Role(
        name=payload.name,
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        permissions=_validated_permissions(payload.permissions),
        is_system=False,
    )

    db.add(role)
    db.flush()

    audit.record(
        db,
        action="admin.role_created",
        user=current_user,
        entity_type="role",
        entity_id=role.id,
        details={"name": role.name},
        request=request,
    )

    db.commit()
    db.refresh(role)

    return role


@router.patch(
    "/{role_id}",
    response_model=RoleRead,
    summary="ویرایش نقش و سطح دسترسی",
)
def update_role(
    role_id: uuid.UUID,
    payload: RoleUpdate,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.ROLES_WRITE)),
    db: Session = Depends(get_db),
) -> Role:
    role = _get_role_or_404(db, role_id)

    update_data = payload.model_dump(exclude_unset=True)

    if "name" in update_data and update_data["name"] != role.name:
        if role.is_system:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="شناسه نقش‌های سیستمی قابل تغییر نیست.",
            )

        if db.scalar(select(Role).where(Role.name == update_data["name"])):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="نقشی با این شناسه از قبل وجود دارد.",
            )

        role.name = update_data["name"]

    if "title" in update_data and update_data["title"]:
        role.title = update_data["title"].strip()

    if "description" in update_data:
        role.description = (
            update_data["description"].strip() if update_data["description"] else None
        )

    if update_data.get("permissions") is not None:
        if role.is_system and not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="تغییر دسترسی نقش‌های سیستمی فقط برای مدیر اصلی مجاز است.",
            )

        role.permissions = _validated_permissions(update_data["permissions"])

    audit.record(
        db,
        action="admin.role_updated",
        user=current_user,
        entity_type="role",
        entity_id=role.id,
        details={"fields": sorted(update_data.keys())},
        request=request,
    )

    db.commit()
    db.refresh(role)

    return role


@router.delete(
    "/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="حذف نقش",
)
def delete_role(
    role_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.ROLES_WRITE)),
    db: Session = Depends(get_db),
) -> None:
    role = _get_role_or_404(db, role_id)

    if role.is_system:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="نقش‌های سیستمی قابل حذف نیستند.",
        )

    if db.scalar(select(User).where(User.role_id == role.id).limit(1)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="این نقش به کاربرانی اختصاص یافته است؛ ابتدا نقش آن‌ها را تغییر دهید.",
        )

    audit.record(
        db,
        action="admin.role_deleted",
        user=current_user,
        entity_type="role",
        entity_id=role.id,
        details={"name": role.name},
        request=request,
    )

    db.delete(role)
    db.commit()

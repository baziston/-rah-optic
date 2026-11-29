"""Category endpoints.

Public reads list active categories. Writes require a panel permission.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.deps import get_optional_user, require_permissions
from backend.app.core.permissions import Permission, has_permission
from backend.app.db.session import get_db
from backend.app.models.category import Category
from backend.app.models.user import User
from backend.app.schemas.category import (
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
)
from backend.app.services import audit

router = APIRouter(
    prefix="/categories",
    tags=["Categories"],
)


def _get_category_or_404(db: Session, category_id: uuid.UUID) -> Category:
    category = db.get(Category, category_id)

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="دسته‌بندی یافت نشد.",
        )

    return category


def _ensure_slug_is_free(
    db: Session,
    slug: str,
    exclude_id: uuid.UUID | None = None,
) -> None:
    statement = select(Category).where(Category.slug == slug)

    if exclude_id is not None:
        statement = statement.where(Category.id != exclude_id)

    if db.scalar(statement):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="دسته‌بندی دیگری با این slug وجود دارد.",
        )


@router.post(
    "/",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="ایجاد دسته‌بندی",
)
def create_category(
    category_data: CategoryCreate,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CATEGORIES_WRITE)),
    db: Session = Depends(get_db),
) -> Category:
    _ensure_slug_is_free(db, category_data.slug)

    if category_data.parent_id:
        if db.get(Category, category_data.parent_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="دسته‌بندی والد یافت نشد.",
            )

    category = Category(**category_data.model_dump())

    db.add(category)
    db.flush()

    audit.record(
        db,
        action="category.created",
        user=current_user,
        entity_type="category",
        entity_id=category.id,
        details={"slug": category.slug},
        request=request,
    )

    db.commit()
    db.refresh(category)

    return category


@router.get(
    "/",
    response_model=list[CategoryRead],
    summary="فهرست دسته‌بندی‌ها",
)
def list_categories(
    include_inactive: bool = Query(default=False),
    parent_id: uuid.UUID | None = Query(default=None),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> list[Category]:
    statement = select(Category)

    if include_inactive:
        if not has_permission(current_user, Permission.CATEGORIES_READ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="برای مشاهده دسته‌بندی‌های غیرفعال دسترسی لازم است.",
            )
    else:
        statement = statement.where(Category.is_active.is_(True))

    if parent_id is not None:
        statement = statement.where(Category.parent_id == parent_id)

    statement = statement.order_by(Category.sort_order, Category.name)

    return list(db.scalars(statement).all())


@router.get(
    "/{category_id}",
    response_model=CategoryRead,
    summary="جزئیات دسته‌بندی",
)
def get_category(
    category_id: uuid.UUID,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Category:
    category = _get_category_or_404(db, category_id)

    if not category.is_active and not has_permission(
        current_user, Permission.CATEGORIES_READ
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="دسته‌بندی یافت نشد.",
        )

    return category


@router.patch(
    "/{category_id}",
    response_model=CategoryRead,
    summary="ویرایش دسته‌بندی",
)
def update_category(
    category_id: uuid.UUID,
    category_data: CategoryUpdate,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CATEGORIES_WRITE)),
    db: Session = Depends(get_db),
) -> Category:
    category = _get_category_or_404(db, category_id)

    update_data = category_data.model_dump(exclude_unset=True)

    if "slug" in update_data and update_data["slug"] != category.slug:
        _ensure_slug_is_free(db, update_data["slug"], exclude_id=category.id)

    if "parent_id" in update_data:
        parent_id = update_data["parent_id"]

        if parent_id == category.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="یک دسته‌بندی نمی‌تواند والد خودش باشد.",
            )

        if parent_id is not None and db.get(Category, parent_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="دسته‌بندی والد یافت نشد.",
            )

    for field, value in update_data.items():
        setattr(category, field, value)

    audit.record(
        db,
        action="category.updated",
        user=current_user,
        entity_type="category",
        entity_id=category.id,
        details={"fields": sorted(update_data.keys())},
        request=request,
    )

    db.commit()
    db.refresh(category)

    return category


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="حذف دسته‌بندی",
)
def delete_category(
    category_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CATEGORIES_WRITE)),
    db: Session = Depends(get_db),
) -> None:
    category = _get_category_or_404(db, category_id)

    if category.children:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="دسته‌بندی دارای زیرمجموعه قابل حذف نیست.",
        )

    if category.products:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="دسته‌بندی دارای محصول قابل حذف نیست.",
        )

    audit.record(
        db,
        action="category.deleted",
        user=current_user,
        entity_type="category",
        entity_id=category.id,
        details={"slug": category.slug},
        request=request,
    )

    db.delete(category)
    db.commit()

"""Product catalogue endpoints.

Public reads expose only active products. Writes require a panel permission, and
an inactive product is only visible to a user holding `products:read`.
"""

import uuid
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from backend.app.core.deps import get_optional_user, require_permissions
from backend.app.core.pagination import (
    PageParams,
    build_page,
    like_pattern,
    page_params,
    paginate,
)
from backend.app.core.permissions import Permission, has_permission
from backend.app.db.session import get_db
from backend.app.models.category import Category
from backend.app.models.product import Product
from backend.app.models.user import User
from backend.app.schemas.common import Page
from backend.app.schemas.product import (
    ProductCreate,
    ProductDetailRead,
    ProductRead,
    ProductUpdate,
)
from backend.app.services import audit

router = APIRouter(
    prefix="/products",
    tags=["Products"],
)

SORT_OPTIONS = {
    "newest": Product.created_at.desc(),
    "oldest": Product.created_at.asc(),
    "price_asc": Product.price.asc(),
    "price_desc": Product.price.desc(),
    "name": Product.name.asc(),
}

SortOption = Literal["newest", "oldest", "price_asc", "price_desc", "name"]

INACTIVE_FORBIDDEN_DETAIL = "برای مشاهده محصولات غیرفعال دسترسی لازم است."
SALE_PRICE_DETAIL = "قیمت با تخفیف نمی‌تواند بیشتر از قیمت اصلی باشد."


def check_product_uniqueness(
    db: Session,
    slug: str | None = None,
    sku: str | None = None,
    exclude_id: uuid.UUID | None = None,
) -> None:
    if slug is not None:
        statement = select(Product).where(Product.slug == slug)

        if exclude_id is not None:
            statement = statement.where(Product.id != exclude_id)

        if db.scalar(statement):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="محصولی با این شناسه یکتا (slug) وجود دارد.",
            )

    if sku is not None:
        statement = select(Product).where(Product.sku == sku)

        if exclude_id is not None:
            statement = statement.where(Product.id != exclude_id)

        if db.scalar(statement):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="محصولی با این کد کالا (SKU) وجود دارد.",
            )


def check_category(
    db: Session,
    category_id: uuid.UUID | None,
) -> None:
    if category_id is None:
        return

    if db.get(Category, category_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="دسته‌بندی یافت نشد.",
        )


def _can_moderate(current_user: User | None) -> bool:
    return has_permission(current_user, Permission.PRODUCTS_READ)


def _get_product_or_404(
    db: Session,
    product_id: uuid.UUID,
    *,
    load_variants: bool = False,
) -> Product:
    statement = select(Product).where(Product.id == product_id)

    if load_variants:
        statement = statement.options(selectinload(Product.variants))

    product = db.scalar(statement)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="محصول یافت نشد.",
        )

    return product


def _ensure_sale_price_is_sane(
    price: Decimal,
    sale_price: Decimal | None,
) -> None:
    if sale_price is not None and sale_price > price:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=SALE_PRICE_DETAIL,
        )


@router.post(
    "/",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
    summary="ایجاد محصول",
)
def create_product(
    product_data: ProductCreate,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.PRODUCTS_WRITE)),
    db: Session = Depends(get_db),
) -> Product:
    check_product_uniqueness(
        db,
        slug=product_data.slug,
        sku=product_data.sku,
    )

    check_category(db, product_data.category_id)

    product = Product(**product_data.model_dump())

    db.add(product)
    db.flush()

    audit.record(
        db,
        action="product.created",
        user=current_user,
        entity_type="product",
        entity_id=product.id,
        details={"sku": product.sku},
        request=request,
    )

    db.commit()
    db.refresh(product)

    return product


@router.get(
    "/",
    response_model=Page[ProductRead],
    summary="فهرست محصولات با جست‌وجو، فیلتر و صفحه‌بندی",
)
def list_products(
    params: PageParams = Depends(page_params),
    q: str | None = Query(
        default=None,
        max_length=100,
        description="جست‌وجو در نام، برند و کد کالا",
    ),
    category_id: uuid.UUID | None = Query(default=None),
    brand: str | None = Query(default=None, max_length=150),
    is_featured: bool | None = Query(default=None),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    include_inactive: bool = Query(
        default=False,
        description="نیازمند دسترسی products:read",
    ),
    sort: SortOption = Query(default="newest"),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    statement = select(Product)

    if include_inactive:
        if not _can_moderate(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=INACTIVE_FORBIDDEN_DETAIL,
            )
    else:
        statement = statement.where(Product.is_active.is_(True))

    if q and q.strip():
        pattern = like_pattern(q.strip())
        statement = statement.where(
            or_(
                Product.name.ilike(pattern, escape="\\"),
                Product.name_en.ilike(pattern, escape="\\"),
                Product.sku.ilike(pattern, escape="\\"),
                Product.brand.ilike(pattern, escape="\\"),
                Product.short_description.ilike(pattern, escape="\\"),
            )
        )

    if category_id is not None:
        statement = statement.where(Product.category_id == category_id)

    if brand:
        statement = statement.where(Product.brand == brand)

    if is_featured is not None:
        statement = statement.where(Product.is_featured.is_(is_featured))

    if min_price is not None:
        statement = statement.where(Product.price >= min_price)

    if max_price is not None:
        statement = statement.where(Product.price <= max_price)

    statement = statement.order_by(SORT_OPTIONS[sort])

    items, total = paginate(db, statement, params)

    return build_page(items, total, params, ProductRead)


@router.get(
    "/slug/{slug}",
    response_model=ProductDetailRead,
    summary="جزئیات محصول بر اساس slug",
)
def get_product_by_slug(
    slug: str,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Product:
    product = db.scalar(
        select(Product)
        .where(Product.slug == slug)
        .options(selectinload(Product.variants))
    )

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="محصول یافت نشد.",
        )

    if not product.is_active and not _can_moderate(current_user):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="محصول یافت نشد.",
        )

    return product


@router.get(
    "/{product_id}",
    response_model=ProductDetailRead,
    summary="جزئیات محصول همراه با تنوع‌ها",
)
def get_product(
    product_id: uuid.UUID,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Product:
    product = _get_product_or_404(db, product_id, load_variants=True)

    if not product.is_active and not _can_moderate(current_user):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="محصول یافت نشد.",
        )

    return product


@router.patch(
    "/{product_id}",
    response_model=ProductRead,
    summary="ویرایش محصول",
)
def update_product(
    product_id: uuid.UUID,
    product_data: ProductUpdate,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.PRODUCTS_WRITE)),
    db: Session = Depends(get_db),
) -> Product:
    product = _get_product_or_404(db, product_id)

    update_data = product_data.model_dump(exclude_unset=True)

    check_product_uniqueness(
        db,
        slug=update_data.get("slug"),
        sku=update_data.get("sku"),
        exclude_id=product.id,
    )

    if "category_id" in update_data:
        check_category(db, update_data["category_id"])

    effective_price = update_data.get("price", product.price)
    effective_sale_price = update_data.get("sale_price", product.sale_price)

    _ensure_sale_price_is_sane(effective_price, effective_sale_price)

    for field, value in update_data.items():
        setattr(product, field, value)

    audit.record(
        db,
        action="product.updated",
        user=current_user,
        entity_type="product",
        entity_id=product.id,
        details={"fields": sorted(update_data.keys())},
        request=request,
    )

    db.commit()
    db.refresh(product)

    return product


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="حذف محصول",
)
def delete_product(
    product_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.PRODUCTS_WRITE)),
    db: Session = Depends(get_db),
) -> None:
    product = _get_product_or_404(db, product_id)

    audit.record(
        db,
        action="product.deleted",
        user=current_user,
        entity_type="product",
        entity_id=product.id,
        details={"sku": product.sku},
        request=request,
    )

    db.delete(product)
    db.commit()

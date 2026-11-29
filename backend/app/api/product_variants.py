"""Product variant endpoints.

A variant carries its own SKU, price, stock, attributes and image. A product
without variants is sold directly; a product with variants requires the customer
to pick one active variant first.
"""

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.deps import get_optional_user, require_permissions
from backend.app.core.permissions import Permission, has_permission
from backend.app.db.session import get_db
from backend.app.models.product import Product
from backend.app.models.product_variant import ProductVariant
from backend.app.models.user import User
from backend.app.schemas.product_variant import (
    VariantCreate,
    VariantRead,
    VariantUpdate,
)
from backend.app.services import audit

router = APIRouter(prefix="/variants", tags=["Product Variants"])
product_router = APIRouter(prefix="/products", tags=["Product Variants"])

SALE_PRICE_DETAIL = "قیمت با تخفیف نمی‌تواند بیشتر از قیمت اصلی باشد."


def _get_product_or_404(db: Session, product_id: uuid.UUID) -> Product:
    product = db.get(Product, product_id)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="محصول یافت نشد.",
        )

    return product


def _get_variant_or_404(db: Session, variant_id: uuid.UUID) -> ProductVariant:
    variant = db.get(ProductVariant, variant_id)

    if variant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="تنوع محصول یافت نشد.",
        )

    return variant


def _ensure_sku_is_free(
    db: Session,
    sku: str,
    exclude_id: uuid.UUID | None = None,
) -> None:
    statement = select(ProductVariant).where(ProductVariant.sku == sku)

    if exclude_id is not None:
        statement = statement.where(ProductVariant.id != exclude_id)

    if db.scalar(statement):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="تنوع دیگری با این کد کالا (SKU) وجود دارد.",
        )


def _ensure_sale_price_is_sane(
    price: Decimal,
    sale_price: Decimal | None,
) -> None:
    if sale_price is not None and sale_price > price:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=SALE_PRICE_DETAIL,
        )


@product_router.get(
    "/{product_id}/variants",
    response_model=list[VariantRead],
    summary="تنوع‌های یک محصول",
)
def list_variants(
    product_id: uuid.UUID,
    include_inactive: bool = Query(default=False),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> list[ProductVariant]:
    _get_product_or_404(db, product_id)

    statement = select(ProductVariant).where(ProductVariant.product_id == product_id)

    if include_inactive:
        if not has_permission(current_user, Permission.VARIANTS_READ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="برای مشاهده تنوع‌های غیرفعال دسترسی لازم است.",
            )
    else:
        statement = statement.where(ProductVariant.is_active.is_(True))

    statement = statement.order_by(ProductVariant.created_at.asc())

    return list(db.scalars(statement).all())


@product_router.post(
    "/{product_id}/variants",
    response_model=VariantRead,
    status_code=status.HTTP_201_CREATED,
    summary="افزودن تنوع به محصول",
)
def create_variant(
    product_id: uuid.UUID,
    payload: VariantCreate,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.VARIANTS_WRITE)),
    db: Session = Depends(get_db),
) -> ProductVariant:
    _get_product_or_404(db, product_id)

    _ensure_sku_is_free(db, payload.sku)

    variant = ProductVariant(
        product_id=product_id,
        **payload.model_dump(),
    )

    db.add(variant)
    db.flush()

    audit.record(
        db,
        action="variant.created",
        user=current_user,
        entity_type="product_variant",
        entity_id=variant.id,
        details={"sku": variant.sku, "product_id": str(product_id)},
        request=request,
    )

    db.commit()
    db.refresh(variant)

    return variant


@router.get(
    "/{variant_id}",
    response_model=VariantRead,
    summary="جزئیات یک تنوع",
)
def get_variant(
    variant_id: uuid.UUID,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> ProductVariant:
    variant = _get_variant_or_404(db, variant_id)

    if not variant.is_active and not has_permission(
        current_user, Permission.VARIANTS_READ
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="تنوع محصول یافت نشد.",
        )

    return variant


@router.patch(
    "/{variant_id}",
    response_model=VariantRead,
    summary="ویرایش تنوع",
)
def update_variant(
    variant_id: uuid.UUID,
    payload: VariantUpdate,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.VARIANTS_WRITE)),
    db: Session = Depends(get_db),
) -> ProductVariant:
    variant = _get_variant_or_404(db, variant_id)

    update_data = payload.model_dump(exclude_unset=True)

    if update_data.get("sku") is not None:
        _ensure_sku_is_free(db, update_data["sku"], exclude_id=variant.id)

    effective_price = update_data.get("price", variant.price)
    effective_sale_price = update_data.get("sale_price", variant.sale_price)

    _ensure_sale_price_is_sane(effective_price, effective_sale_price)

    for field, value in update_data.items():
        setattr(variant, field, value)

    audit.record(
        db,
        action="variant.updated",
        user=current_user,
        entity_type="product_variant",
        entity_id=variant.id,
        details={"fields": sorted(update_data.keys())},
        request=request,
    )

    db.commit()
    db.refresh(variant)

    return variant


@router.delete(
    "/{variant_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="حذف تنوع",
)
def delete_variant(
    variant_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.VARIANTS_WRITE)),
    db: Session = Depends(get_db),
) -> None:
    variant = _get_variant_or_404(db, variant_id)

    audit.record(
        db,
        action="variant.deleted",
        user=current_user,
        entity_type="product_variant",
        entity_id=variant.id,
        details={"sku": variant.sku},
        request=request,
    )

    db.delete(variant)
    db.commit()

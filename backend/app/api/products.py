
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.models.category import Category
from backend.app.models.product import Product
from backend.app.schemas.product import (
    ProductCreate,
    ProductRead,
    ProductUpdate,
)


router = APIRouter(
    prefix="/products",
    tags=["Products"],
)


def check_product_uniqueness(
    db: Session,
    slug: str | None = None,
    sku: str | None = None,
    exclude_id: uuid.UUID | None = None,
):
    if slug is not None:
        statement = select(Product).where(Product.slug == slug)

        if exclude_id is not None:
            statement = statement.where(Product.id != exclude_id)

        if db.scalar(statement):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Product slug already exists",
            )

    if sku is not None:
        statement = select(Product).where(Product.sku == sku)

        if exclude_id is not None:
            statement = statement.where(Product.id != exclude_id)

        if db.scalar(statement):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Product SKU already exists",
            )


def check_category(
    db: Session,
    category_id: uuid.UUID | None,
):
    if category_id is None:
        return

    category = db.get(Category, category_id)

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )


@router.post(
    "/",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
)
def create_product(
    product_data: ProductCreate,
    db: Session = Depends(get_db),
):
    check_product_uniqueness(
        db,
        slug=product_data.slug,
        sku=product_data.sku,
    )

    check_category(db, product_data.category_id)

    product = Product(**product_data.model_dump())

    db.add(product)
    db.commit()
    db.refresh(product)

    return product


@router.get(
    "/",
    response_model=list[ProductRead],
)
def list_products(
    db: Session = Depends(get_db),
):
    statement = select(Product).order_by(Product.created_at.desc())

    return db.scalars(statement).all()


@router.get(
    "/{product_id}",
    response_model=ProductRead,
)
def get_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    return product


@router.patch(
    "/{product_id}",
    response_model=ProductRead,
)
def update_product(
    product_id: uuid.UUID,
    product_data: ProductUpdate,
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    update_data = product_data.model_dump(exclude_unset=True)

    check_product_uniqueness(
        db,
        slug=update_data.get("slug"),
        sku=update_data.get("sku"),
        exclude_id=product.id,
    )

    if "category_id" in update_data:
        check_category(db, update_data["category_id"])

    for field, value in update_data.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)

    return product


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    db.delete(product)
    db.commit()

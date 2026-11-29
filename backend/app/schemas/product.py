import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ProductBase(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    name_en: str | None = Field(default=None, max_length=200)
    slug: str = Field(min_length=2, max_length=220)
    sku: str = Field(min_length=2, max_length=100)

    short_description: str | None = Field(default=None, max_length=500)
    description: str | None = None

    price: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    sale_price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=14,
        decimal_places=2,
    )

    stock_quantity: int = Field(default=0, ge=0)

    brand: str | None = Field(default=None, max_length=150)
    category_id: uuid.UUID | None = None

    is_active: bool = True
    is_featured: bool = False

    meta_title: str | None = Field(default=None, max_length=250)
    meta_description: str | None = Field(default=None, max_length=500)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    name_en: str | None = Field(default=None, max_length=200)
    slug: str | None = Field(default=None, min_length=2, max_length=220)
    sku: str | None = Field(default=None, min_length=2, max_length=100)

    short_description: str | None = Field(default=None, max_length=500)
    description: str | None = None

    price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=14,
        decimal_places=2,
    )
    sale_price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=14,
        decimal_places=2,
    )

    stock_quantity: int | None = Field(default=None, ge=0)

    brand: str | None = Field(default=None, max_length=150)
    category_id: uuid.UUID | None = None

    is_active: bool | None = None
    is_featured: bool | None = None

    meta_title: str | None = Field(default=None, max_length=250)
    meta_description: str | None = Field(default=None, max_length=500)


class ProductRead(ProductBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
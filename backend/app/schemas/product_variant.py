"""Product variant schemas.

A variant is one sellable form of a product (e.g. a specific frame colour and
size combination). `attributes` is a free-form mapping so the shop can declare
any axis, not only colour or size.
"""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class VariantBase(BaseModel):
    sku: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=1, max_length=200)
    price: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    sale_price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=14,
        decimal_places=2,
    )
    stock_quantity: int = Field(default=0, ge=0)
    attributes: dict[str, str] = Field(default_factory=dict)
    image_url: str | None = Field(default=None, max_length=500)
    is_active: bool = True


class VariantCreate(VariantBase):
    @model_validator(mode="after")
    def _sale_price_not_above_price(self):
        if self.sale_price is not None and self.sale_price > self.price:
            raise ValueError("قیمت با تخفیف نمی‌تواند بیشتر از قیمت اصلی باشد.")

        return self


class VariantUpdate(BaseModel):
    sku: str | None = Field(default=None, min_length=2, max_length=100)
    name: str | None = Field(default=None, min_length=1, max_length=200)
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
    attributes: dict[str, str] | None = None
    image_url: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None


class VariantRead(VariantBase):
    id: uuid.UUID
    product_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

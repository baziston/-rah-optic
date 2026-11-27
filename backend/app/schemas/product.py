import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.schemas.product_variant import VariantRead


class ProductOption(BaseModel):
    """One declared variant axis of a product.

    Example: `{"name": "رنگ فریم", "values": ["مشکی", "طلایی"]}`.
    """

    name: str = Field(min_length=1, max_length=80)
    values: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def _values_must_be_unique(self):
        cleaned = [value.strip() for value in self.values]

        if any(not value for value in cleaned):
            raise ValueError("مقدارهای ویژگی نمی‌توانند خالی باشند.")

        if len(set(cleaned)) != len(cleaned):
            raise ValueError("مقدارهای ویژگی باید یکتا باشند.")

        return self


def _check_unique_option_names(options: list[ProductOption]) -> list[ProductOption]:
    names = [option.name.strip() for option in options]

    if len(set(names)) != len(names):
        raise ValueError("نام ویژگی‌های تنوع محصول باید یکتا باشد.")

    return options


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

    options: list[ProductOption] = Field(default_factory=list)

    meta_title: str | None = Field(default=None, max_length=250)
    meta_description: str | None = Field(default=None, max_length=500)


class ProductCreate(ProductBase):
    @model_validator(mode="after")
    def _validate(self):
        if self.sale_price is not None and self.sale_price > self.price:
            raise ValueError("قیمت با تخفیف نمی‌تواند بیشتر از قیمت اصلی باشد.")

        _check_unique_option_names(self.options)

        return self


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

    options: list[ProductOption] | None = None

    meta_title: str | None = Field(default=None, max_length=250)
    meta_description: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _validate(self):
        if self.options is not None:
            _check_unique_option_names(self.options)

        return self


class ProductRead(ProductBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProductDetailRead(ProductRead):
    variants: list[VariantRead] = Field(default_factory=list)

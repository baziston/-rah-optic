from decimal import Decimal
import uuid
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import BaseModel


class Product(BaseModel):
    __tablename__ = "products"

    __table_args__ = (
    CheckConstraint(
        "price >= 0",
        name="ck_products_price_nonnegative",
    ),
    CheckConstraint(
        "sale_price IS NULL OR sale_price >= 0",
        name="ck_products_sale_price_nonnegative",
    ),
    CheckConstraint(
        "stock_quantity >= 0",
        name="ck_products_stock_nonnegative",
    ),
)

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    name_en: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )

    slug: Mapped[str] = mapped_column(
        String(220),
        unique=True,
        index=True,
        nullable=False,
    )

    sku: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
    )

    short_description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    sale_price: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True,
    )

    stock_quantity: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    brand: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    category_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    is_featured: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    # Declared variant axes, e.g. [{"name": "رنگ فریم", "values": ["مشکی", "طلایی"]}].
    # Free-form: the shop is not limited to colour or size.
    options: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        server_default=text("'[]'::json"),
    )

    meta_title: Mapped[str | None] = mapped_column(
        String(250),
        nullable=True,
    )

    meta_description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    category = relationship(
    "Category",
    back_populates="products",
)

    variants = relationship(
    "ProductVariant",
    back_populates="product",
    cascade="all, delete-orphan",
)
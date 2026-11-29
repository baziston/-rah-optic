"""Shared pagination helpers."""

from dataclasses import dataclass
from typing import Any

from fastapi import Query
from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from backend.app.schemas.common import Page

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


@dataclass(slots=True)
class PageParams:
    page: int = 1
    page_size: int = DEFAULT_PAGE_SIZE

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def page_params(
    page: int = Query(default=1, ge=1, le=10_000, description="شماره صفحه (از ۱)"),
    page_size: int = Query(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description="تعداد آیتم در هر صفحه",
    ),
) -> PageParams:
    return PageParams(page=page, page_size=page_size)


def paginate(
    db: Session,
    statement: Select[Any],
    params: PageParams,
) -> tuple[list[Any], int]:
    """Run a counting query and a paged query for the same statement."""
    count_statement = select(func.count()).select_from(
        statement.order_by(None).subquery()
    )

    total = db.scalar(count_statement) or 0

    items = list(
        db.scalars(statement.offset(params.offset).limit(params.page_size)).all()
    )

    return items, total


def build_page(
    items: list[Any],
    total: int,
    params: PageParams,
    schema: type[BaseModel] | None = None,
) -> Page[Any]:
    """Wrap a slice of results.

    Pass `schema` to validate ORM rows up front, so the response model never has
    to guess how to read an attribute object.
    """
    if schema is not None:
        items = [schema.model_validate(item) for item in items]

    return Page(
        items=items,
        total=total,
        page=params.page,
        page_size=params.page_size,
    )


def like_pattern(value: str) -> str:
    """Escape LIKE metacharacters so user input is matched literally."""
    escaped = (
        value.replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )

    return f"%{escaped}%"

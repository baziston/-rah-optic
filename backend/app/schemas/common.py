from typing import Generic, TypeVar

from pydantic import BaseModel, computed_field

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """A page of results plus the numbers a UI needs for pagination."""

    items: list[T]
    total: int = 0
    page: int = 1
    page_size: int = 20

    @computed_field
    @property
    def pages(self) -> int:
        if self.page_size <= 0:
            return 0

        return (self.total + self.page_size - 1) // self.page_size


class Message(BaseModel):
    detail: str

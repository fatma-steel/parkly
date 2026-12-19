"""Reusable pagination request and response models."""

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageParams(BaseModel):
    """Validated pagination query parameters.

    Example::

        async def list_items(params: PageParams = Depends()):
            return await repository.list(params.page, params.size)
    """

    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int = Field(ge=1)
    size: int = Field(ge=1, le=100)

    @classmethod
    def from_items(cls, items: list[T], params: PageParams) -> "Page[T]":
        start = (params.page - 1) * params.size
        return cls(
            items=items[start : start + params.size],
            total=len(items),
            page=params.page,
            size=params.size,
        )


def page_slice(items: list[T], page: int, size: int) -> Page[T]:
    return Page.from_items(items, PageParams(page=page, size=size))


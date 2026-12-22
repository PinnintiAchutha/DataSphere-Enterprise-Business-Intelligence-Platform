"""Pagination models and helper utilities for list endpoints and datasets."""

from math import ceil
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageParams(BaseModel):
    """Standard pagination query parameters."""

    page: int = Field(default=1, ge=1, description="1-indexed page number")
    page_size: int = Field(default=25, ge=1, le=500, description="Items per page")

    @property
    def offset(self) -> int:
        """Compute SQL OFFSET value."""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """Compute SQL LIMIT value."""
        return self.page_size


class PageMeta(BaseModel):
    """Metadata describing a paginated result set."""

    page: int
    page_size: int
    total_items: int
    total_pages: int
    has_next: bool
    has_previous: bool


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated API response envelope."""

    items: list[T]
    meta: PageMeta


def paginate_sequence(
    items: list[T],
    page: int = 1,
    page_size: int = 25,
) -> PaginatedResponse[T]:
    """Paginate an in-memory sequence into a PaginatedResponse."""
    total_items = len(items)
    total_pages = max(1, ceil(total_items / page_size)) if page_size > 0 else 1
    safe_page = min(max(1, page), total_pages)
    start = (safe_page - 1) * page_size
    end = start + page_size
    return PaginatedResponse(
        items=items[start:end],
        meta=PageMeta(
            page=safe_page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
            has_next=safe_page < total_pages,
            has_previous=safe_page > 1,
        ),
    )

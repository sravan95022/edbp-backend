"""
Pagination — one shared pattern instead of each module inventing its own
skip/limit convention.

PageParams is a FastAPI dependency: `page: PageParams = Depends()` gives
every route `page`/`page_size` query params with sane bounds. paginate()
wraps any SQLAlchemy Query, running exactly two queries (count + page) and
returning a Page[T] envelope with the metadata a frontend needs to render
pager controls without a second round-trip.
"""
from typing import Generic, TypeVar, List
from math import ceil

from fastapi import Query
from pydantic import BaseModel
from sqlalchemy.orm import Query as SAQuery

T = TypeVar("T")


class PageParams:
    def __init__(
        self,
        page: int = Query(1, ge=1, description="1-indexed page number"),
        page_size: int = Query(20, ge=1, le=200, description="Items per page (max 200)"),
    ):
        self.page = page
        self.page_size = page_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class Page(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool


def paginate(query: SAQuery, params: PageParams, schema) -> Page:
    total = query.count()
    rows = query.offset(params.offset).limit(params.page_size).all()
    total_pages = ceil(total / params.page_size) if total else 0
    return Page(
        items=[schema.model_validate(r) for r in rows],
        total=total,
        page=params.page,
        page_size=params.page_size,
        total_pages=total_pages,
        has_next=params.page < total_pages,
        has_previous=params.page > 1,
    )

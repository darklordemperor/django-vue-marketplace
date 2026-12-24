"""Storage-neutral pagination contracts for application queries."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PageParams:
    """Normalized page number and page size query parameters."""

    page: int = 1
    page_size: int = 12

    def normalized(self, *, max_page_size: int = 50) -> PageParams:
        safe_page = max(1, self.page)
        safe_size = min(max(1, self.page_size), max_page_size)
        return PageParams(page=safe_page, page_size=safe_size)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


@dataclass(frozen=True, slots=True)
class PagedResult[T]:
    """Generic paginated query result envelope."""

    items: tuple[T, ...]
    total_count: int
    page: int
    page_size: int

    @property
    def total_pages(self) -> int:
        if self.total_count == 0:
            return 0
        return (self.total_count + self.page_size - 1) // self.page_size

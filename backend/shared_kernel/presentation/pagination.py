"""Shared ?page= and ?page_size= query parsing for paginated DRF endpoints."""

from drf_spectacular.utils import OpenApiParameter
from rest_framework.request import Request

from shared_kernel.application.pagination import PageParams
from shared_kernel.domain.exceptions import ValidationDomainError

PAGE_QUERY_PARAMETERS = [
    OpenApiParameter(name="page", type=int, required=False),
    OpenApiParameter(name="page_size", type=int, required=False),
]


def parse_page_params(request: Request, *, default_page_size: int) -> PageParams:
    """Read page parameters, rejecting non-integers with the standard 400 envelope."""

    def _read(name: str, default: int) -> int:
        raw = request.query_params.get(name)
        if raw is None or raw == "":
            return default
        try:
            return int(raw)
        except ValueError as exc:
            raise ValidationDomainError(f"Query parameter '{name}' must be an integer.") from exc

    return PageParams(page=_read("page", 1), page_size=_read("page_size", default_page_size))

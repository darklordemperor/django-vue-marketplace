"""Value objects and enums for catalog products and SKU codes."""

import re
from dataclasses import dataclass
from enum import StrEnum

from shared_kernel.domain.exceptions import ValidationDomainError

_SKU_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9_-]{2,63}$")


class ProductStatus(StrEnum):
    """Publication lifecycle states of a marketplace product."""

    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


@dataclass(frozen=True, slots=True)
class SkuCode:
    """Normalized uppercase SKU identifier (3..64 chars, A-Z, 0-9, -, _)."""

    value: str

    def __init__(self, raw: str) -> None:
        normalized = raw.strip().upper()
        if not _SKU_PATTERN.match(normalized):
            raise ValidationDomainError(
                f"Invalid SKU code '{raw}': use 3-64 alphanumeric characters, '-', or '_'."
            )
        object.__setattr__(self, "value", normalized)

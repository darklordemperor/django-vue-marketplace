"""Pure domain slug normalization helper."""

import re

from shared_kernel.domain.exceptions import ValidationDomainError

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def slugify_identifier(raw: str, *, field_name: str = "slug") -> str:
    """Normalize arbitrary display text into a URL-safe lowercase slug."""
    cleaned = _NON_ALNUM.sub("-", raw.strip().lower()).strip("-")
    if len(cleaned) < 2:
        raise ValidationDomainError(
            f"'{field_name}' must contain at least 2 alphanumeric characters."
        )
    return cleaned[:120]

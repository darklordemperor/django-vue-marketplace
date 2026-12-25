"""Shared by all tests."""

from collections.abc import Iterator

import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def _empty_cache() -> Iterator[None]:
    """The database is rolled back after a test, so cached copies of it must go too."""
    cache.clear()
    yield
    cache.clear()

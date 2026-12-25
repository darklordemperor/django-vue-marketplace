"""Read-through cache that never brings back data from before a change."""

import uuid
from collections.abc import Callable
from typing import cast

from django.core.cache import cache
from django.db import transaction


class FreshCache:
    """Caches what `load` returns until the time is up or a change is saved.

    Deleting a key is not enough: a reader that queried the database just before the change
    could store its old result just after the deletion. So every group of entries has a
    version, which is part of the key. A change starts a new version after the commit, and a
    late reader only fills the old one, which nobody reads any more.
    """

    def __init__(self, prefix: str, *, ttl_seconds: int) -> None:
        self._prefix = prefix
        self._ttl_seconds = ttl_seconds

    def get_or_load[T](self, group: str, load: Callable[[], T | None]) -> T | None:
        version = cache.get_or_set(self._version_key(group), self._new_version, timeout=None)
        key = f"{self._prefix}{group}:{version}"
        cached = cast("T | None", cache.get(key))
        if cached is not None:
            return cached
        loaded = load()
        if loaded is not None:
            cache.set(key, loaded, timeout=self._ttl_seconds)
        return loaded

    def forget(self, group: str) -> None:
        """Start a new version once the current transaction is saved."""
        transaction.on_commit(
            lambda: cache.set(self._version_key(group), self._new_version(), timeout=None),
            robust=True,
        )

    def _version_key(self, group: str) -> str:
        return f"{self._prefix}{group}:version"

    @staticmethod
    def _new_version() -> str:
        return uuid.uuid4().hex

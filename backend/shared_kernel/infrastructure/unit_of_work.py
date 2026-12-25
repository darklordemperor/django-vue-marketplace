"""Django transaction.atomic adapter implementing AbstractUnitOfWork."""

from collections.abc import Callable
from types import TracebackType

from django.db import transaction
from django.db.transaction import Atomic


class DjangoUnitOfWork:
    """Wraps Django's atomic block so use cases stay ORM-agnostic."""

    def __init__(self) -> None:
        self._atomic: Atomic | None = None

    def __enter__(self) -> DjangoUnitOfWork:
        self._atomic = transaction.atomic()
        self._atomic.__enter__()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._atomic is not None:
            self._atomic.__exit__(exc_type, exc_val, exc_tb)
            self._atomic = None

    def on_commit(self, callback: Callable[[], None]) -> None:
        """Schedule a side effect only after the PostgreSQL transaction commits.

        The data is already saved by then, so a failing side effect is logged, not raised.
        """
        transaction.on_commit(callback, robust=True)

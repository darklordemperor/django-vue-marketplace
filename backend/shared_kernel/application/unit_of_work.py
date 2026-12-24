"""Unit of Work port decoupling transactional boundaries from Django ORM."""

from collections.abc import Callable
from types import TracebackType
from typing import Protocol


class AbstractUnitOfWork(Protocol):
    """Transactional boundary contract for application use cases."""

    def __enter__(self) -> AbstractUnitOfWork: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None: ...

    def on_commit(self, callback: Callable[[], None]) -> None: ...

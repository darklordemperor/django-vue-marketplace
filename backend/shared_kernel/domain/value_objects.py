"""Pure domain value objects shared across bounded contexts."""

from dataclasses import dataclass

from shared_kernel.domain.exceptions import ValidationDomainError


@dataclass(frozen=True, slots=True)
class Money:
    """Immutable monetary value stored in minor units (integer satang)."""

    amount_satang: int
    currency: str = "THB"

    def __post_init__(self) -> None:
        if self.amount_satang < 0:
            raise ValidationDomainError("Monetary amount cannot be negative.")
        if len(self.currency) != 3 or not self.currency.isalpha():
            raise ValidationDomainError("Currency must be a 3-letter ISO code.")

    def add(self, other: Money) -> Money:
        """Add two Money values of the same currency."""
        self._assert_same_currency(other)
        return Money(amount_satang=self.amount_satang + other.amount_satang, currency=self.currency)

    def multiply(self, quantity: int) -> Money:
        """Multiply money by a non-negative integer quantity."""
        if quantity < 0:
            raise ValidationDomainError("Quantity cannot be negative.")
        return Money(amount_satang=self.amount_satang * quantity, currency=self.currency)

    def _assert_same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise ValidationDomainError(
                f"Currency mismatch: cannot combine {self.currency} and {other.currency}."
            )

"""Domain exceptions for catalog categories, products, and SKUs."""

from shared_kernel.domain.exceptions import ConflictDomainError, NotFoundDomainError


class CategoryNotFoundError(NotFoundDomainError):
    """Raised when a referenced category cannot be found."""

    code = "category_not_found"

    def __init__(self) -> None:
        super().__init__("Category not found.")


class CategorySlugAlreadyExistsError(ConflictDomainError):
    """Raised when creating a category with a duplicate slug."""

    code = "category_slug_exists"

    def __init__(self, slug: str) -> None:
        super().__init__(f"Category slug '{slug}' already exists.", details={"slug": slug})


class ProductNotFoundError(NotFoundDomainError):
    """Raised when a product does not exist or belongs to another seller store."""

    code = "product_not_found"

    def __init__(self) -> None:
        super().__init__("Product not found.")


class ProductSlugAlreadyExistsError(ConflictDomainError):
    """Raised when a product slug collides."""

    code = "product_slug_exists"

    def __init__(self, slug: str) -> None:
        super().__init__(f"Product slug '{slug}' already exists.", details={"slug": slug})


class DuplicateSkuCodeError(ConflictDomainError):
    """Raised when one or more SKU codes already exist."""

    code = "duplicate_sku_code"

    def __init__(self, sku_code: str) -> None:
        super().__init__(
            f"SKU code '{sku_code}' is already registered.",
            details={"sku_code": sku_code},
        )

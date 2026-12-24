"""Use case: Platform Admin creates a product category."""

from apps.catalog.application.dto import CategoryResult, CreateCategoryCommand
from apps.catalog.domain.exceptions import CategorySlugAlreadyExistsError
from apps.catalog.domain.repositories import CatalogRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError
from shared_kernel.domain.slugs import slugify_identifier


class CreateCategoryUseCase:
    """Validates and creates an active product category."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        catalog_repo: CatalogRepository,
    ) -> None:
        self._uow = uow
        self._catalog_repo = catalog_repo

    def execute(self, cmd: CreateCategoryCommand) -> CategoryResult:
        cleaned_name = cmd.name.strip()
        if len(cleaned_name) < 2:
            raise ValidationDomainError("Category name must be at least 2 characters.")

        raw_slug = cmd.slug.strip() if cmd.slug and cmd.slug.strip() else cleaned_name
        slug = slugify_identifier(raw_slug, field_name="slug")

        with self._uow:
            if self._catalog_repo.exists_category_slug(slug):
                raise CategorySlugAlreadyExistsError(slug)
            category = self._catalog_repo.create_category(
                name=cleaned_name,
                slug=slug,
                description=cmd.description.strip(),
            )

        return CategoryResult.from_entity(category)

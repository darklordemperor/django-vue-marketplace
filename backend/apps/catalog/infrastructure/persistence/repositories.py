"""PostgreSQL 18 Django ORM implementation of CatalogRepository (N+1 safe)."""

from datetime import UTC, datetime
from uuid import UUID

from django.contrib.postgres.search import (
    SearchQuery,
    SearchRank,
    SearchVector,
    TrigramWordSimilarity,
)
from django.db import IntegrityError, models, transaction

from apps.catalog.domain.entities import (
    AutocompleteSuggestion,
    Category,
    Product,
    ProductImage,
    WishlistItem,
)
from apps.catalog.domain.exceptions import (
    CategorySlugAlreadyExistsError,
    DuplicateSkuCodeError,
    ProductNotFoundError,
    ProductSlugAlreadyExistsError,
)
from apps.catalog.domain.repositories import (
    AttributeFacet,
    BulkProductSpec,
    CatalogFacets,
    CheckoutSkuRecord,
    CreatedSkuRef,
    NewSkuSpec,
    PlatformCatalogCounts,
    ProductFilterCriteria,
)
from apps.catalog.domain.value_objects import ProductStatus
from apps.catalog.infrastructure.persistence.mappers import CatalogMapper
from apps.catalog.infrastructure.persistence.models import (
    CategoryModel,
    ProductImageModel,
    ProductModel,
    ProductSkuModel,
    WishlistItemModel,
)
from shared_kernel.infrastructure.fresh_cache import FreshCache


class DjangoCatalogRepository:
    """Concrete CatalogRepository using select_related + prefetch_related + Redis cache."""

    _categories_cache = FreshCache("catalog:active_categories:v2:", ttl_seconds=300)
    _facets_cache = FreshCache("catalog:facets:v2:", ttl_seconds=180)

    @staticmethod
    def _product_queryset() -> models.QuerySet[ProductModel]:
        return ProductModel.objects.select_related("category").prefetch_related("skus", "images")

    def _invalidate_facets_cache(self, category_slug: str = "") -> None:
        self._facets_cache.forget("")
        if category_slug:
            self._facets_cache.forget(category_slug)

    def exists_category_slug(self, slug: str) -> bool:
        return bool(CategoryModel.objects.filter(slug=slug).exists())

    def create_category(
        self,
        *,
        name: str,
        slug: str,
        description: str,
    ) -> Category:
        try:
            record = CategoryModel.objects.create(
                name=name,
                slug=slug,
                description=description,
                is_active=True,
            )
        except IntegrityError as exc:
            raise CategorySlugAlreadyExistsError(slug) from exc
        self._categories_cache.forget("")
        return CatalogMapper.category_to_domain(record)

    def get_category_by_id(self, category_id: UUID) -> Category | None:
        record = CategoryModel.objects.filter(id=category_id).first()
        return CatalogMapper.category_to_domain(record) if record is not None else None

    def list_active_categories(self) -> tuple[Category, ...]:
        def load() -> tuple[Category, ...]:
            qs = CategoryModel.objects.filter(is_active=True).order_by("name")
            return tuple(CatalogMapper.category_to_domain(rec) for rec in qs)

        return self._categories_cache.get_or_load("", load) or ()

    def exists_product_slug(self, slug: str) -> bool:
        return bool(ProductModel.objects.filter(slug=slug).exists())

    def find_existing_sku_code(self, sku_codes: set[str]) -> str | None:
        existing: str | None = (
            ProductSkuModel.objects.filter(sku_code__in=sku_codes)
            .values_list("sku_code", flat=True)
            .first()
        )
        return existing

    def create_product_with_skus(
        self,
        *,
        store_id: UUID,
        category_id: UUID,
        name: str,
        slug: str,
        description: str,
        status: ProductStatus,
        skus: tuple[NewSkuSpec, ...],
    ) -> Product:
        min_price = min(s.price_satang for s in skus)
        try:
            product_rec = ProductModel.objects.create(
                store_id=store_id,
                category_id=category_id,
                name=name,
                slug=slug,
                description=description,
                status=status.value,
                min_price_satang=min_price,
            )
        except IntegrityError as exc:
            raise ProductSlugAlreadyExistsError(slug) from exc
        try:
            with transaction.atomic():
                ProductSkuModel.objects.bulk_create(
                    [
                        ProductSkuModel(
                            product=product_rec,
                            sku_code=spec.sku_code,
                            price_satang=spec.price_satang,
                            attributes=spec.attributes,
                            is_active=True,
                        )
                        for spec in skus
                    ]
                )
        except IntegrityError as exc:
            taken = self.find_existing_sku_code({spec.sku_code for spec in skus})
            if taken is None:
                raise
            raise DuplicateSkuCodeError(taken) from exc
        reloaded = self._product_queryset().get(id=product_rec.id)
        self._invalidate_facets_cache(reloaded.category.slug)
        return CatalogMapper.product_to_domain(reloaded)

    def get_product_by_id(self, product_id: UUID) -> Product | None:
        record = self._product_queryset().filter(id=product_id).first()
        return CatalogMapper.product_to_domain(record) if record is not None else None

    def get_active_product_by_slug(self, slug: str) -> Product | None:
        record = (
            self._product_queryset()
            .filter(slug=slug, status=ProductStatus.ACTIVE.value, category__is_active=True)
            .first()
        )
        return CatalogMapper.product_to_domain(record) if record is not None else None

    def update_product_status(self, product: Product) -> Product:
        updated_count = ProductModel.objects.filter(id=product.id).update(
            status=product.status.value
        )
        if updated_count == 0:
            raise ProductNotFoundError()
        reloaded = self._product_queryset().get(id=product.id)
        self._invalidate_facets_cache(reloaded.category.slug)
        return CatalogMapper.product_to_domain(reloaded)

    def update_product_details(
        self,
        *,
        product_id: UUID,
        expected_version: int,
        name: str,
        description: str,
        category_id: UUID,
        sku_prices: dict[UUID, int],
    ) -> Product | None:
        with transaction.atomic():
            old = ProductModel.objects.select_related("category").get(id=product_id)
            # The version is part of the UPDATE itself. Of two edits at the same moment, the
            # second waits for the first and then matches no row.
            saved = ProductModel.objects.filter(id=product_id, version=expected_version).update(
                name=name,
                description=description,
                category_id=category_id,
                version=models.F("version") + 1,
                updated_at=datetime.now(UTC),
            )
            if not saved:
                return None
            for sku_id in sorted(sku_prices):
                ProductSkuModel.objects.filter(id=sku_id, product_id=product_id).update(
                    price_satang=sku_prices[sku_id], updated_at=datetime.now(UTC)
                )
            lowest = ProductSkuModel.objects.filter(product_id=product_id).aggregate(
                price=models.Min("price_satang")
            )["price"]
            ProductModel.objects.filter(id=product_id).update(min_price_satang=lowest)
            reloaded = self._product_queryset().get(id=product_id)
            self._invalidate_facets_cache(old.category.slug)
            self._invalidate_facets_cache(reloaded.category.slug)
        return CatalogMapper.product_to_domain(reloaded)

    def list_seller_products(self, store_id: UUID) -> tuple[Product, ...]:
        qs = self._product_queryset().filter(store_id=store_id).order_by("-created_at")
        return tuple(CatalogMapper.product_to_domain(rec) for rec in qs)

    @staticmethod
    def _apply_search_filter(
        qs: models.QuerySet[ProductModel],
        raw_search: str,
    ) -> tuple[models.QuerySet[ProductModel], bool]:
        term = raw_search.strip()
        if not term:
            return (qs, False)
        vector = SearchVector("name", weight="A") + SearchVector("description", weight="B")
        query = SearchQuery(term, search_type="websearch")
        annotated = qs.annotate(
            search_rank=SearchRank(vector, query),
            trgm_sim=TrigramWordSimilarity(term, "name"),
        ).filter(
            models.Q(name__icontains=term)
            | models.Q(description__icontains=term)
            | models.Q(search_rank__gt=0.01)
            | models.Q(trgm_sim__gte=0.35)
        )
        return (annotated, True)

    def search_active_products(
        self,
        *,
        criteria: ProductFilterCriteria,
        offset: int,
        limit: int,
    ) -> tuple[tuple[Product, ...], int]:
        qs = self._product_queryset().filter(
            status=ProductStatus.ACTIVE.value,
            category__is_active=True,
        )
        qs, has_search = self._apply_search_filter(qs, criteria.search)
        if criteria.category_slug.strip():
            qs = qs.filter(category__slug=criteria.category_slug.strip())
        if criteria.store_id is not None:
            qs = qs.filter(store_id=criteria.store_id)
        if criteria.min_price_satang is not None:
            qs = qs.filter(min_price_satang__gte=criteria.min_price_satang)
        if criteria.max_price_satang is not None:
            qs = qs.filter(min_price_satang__lte=criteria.max_price_satang)
        if criteria.attributes:
            for attr_key, attr_value in criteria.attributes:
                qs = qs.filter(
                    skus__is_active=True,
                    skus__attributes__contains={attr_key: attr_value},
                )
            qs = qs.distinct()

        ordering_map = {
            "newest": "-created_at",
            "price_asc": "min_price_satang",
            "price_desc": "-min_price_satang",
            "name_asc": "name",
        }
        if has_search and criteria.ordering == "newest":
            qs = qs.order_by("-trgm_sim", "-search_rank", "-created_at", "-id")
        else:
            order_field = ordering_map.get(criteria.ordering, "-created_at")
            qs = qs.order_by(order_field, "-id")

        total = qs.count()
        sliced = qs[offset : offset + limit]
        page_rows = tuple(CatalogMapper.product_to_domain(rec) for rec in sliced)
        return page_rows, total

    def search_active_products_cursor(
        self,
        *,
        criteria: ProductFilterCriteria,
        cursor_id: UUID | None,
        limit: int,
    ) -> tuple[tuple[Product, ...], str | None, bool]:
        """PostgreSQL 18 UUIDv7 keyset pagination: O(1) index seek with zero OFFSET scan."""
        qs = self._product_queryset().filter(
            status=ProductStatus.ACTIVE.value,
            category__is_active=True,
        )
        qs, _ = self._apply_search_filter(qs, criteria.search)
        if criteria.category_slug.strip():
            qs = qs.filter(category__slug=criteria.category_slug.strip())
        if criteria.store_id is not None:
            qs = qs.filter(store_id=criteria.store_id)
        if criteria.min_price_satang is not None:
            qs = qs.filter(min_price_satang__gte=criteria.min_price_satang)
        if criteria.max_price_satang is not None:
            qs = qs.filter(min_price_satang__lte=criteria.max_price_satang)
        if criteria.attributes:
            for attr_key, attr_value in criteria.attributes:
                qs = qs.filter(
                    skus__is_active=True,
                    skus__attributes__contains={attr_key: attr_value},
                )
            qs = qs.distinct()
        if cursor_id is not None:
            qs = qs.filter(id__lt=cursor_id)

        rows = list(qs.order_by("-id")[: limit + 1])
        has_more = len(rows) > limit
        page_models = rows[:limit]
        next_cursor = str(page_models[-1].id) if has_more and page_models else None
        return (
            tuple(CatalogMapper.product_to_domain(rec) for rec in page_models),
            next_cursor,
            has_more,
        )

    def get_active_skus_by_ids(
        self,
        sku_ids: set[UUID],
    ) -> dict[UUID, CheckoutSkuRecord]:
        if not sku_ids:
            return {}
        qs = ProductSkuModel.objects.select_related("product", "product__category").filter(
            id__in=sku_ids,
            is_active=True,
            product__status=ProductStatus.ACTIVE.value,
            product__category__is_active=True,
        )
        out: dict[UUID, CheckoutSkuRecord] = {}
        for rec in qs:
            raw_attrs = rec.attributes if isinstance(rec.attributes, dict) else {}
            out[rec.id] = CheckoutSkuRecord(
                sku_id=rec.id,
                product_id=rec.product_id,
                store_id=rec.product.store_id,
                product_name=rec.product.name,
                product_slug=rec.product.slug,
                sku_code=rec.sku_code,
                unit_price_satang=int(rec.price_satang),
                attributes={str(k): str(v) for k, v in raw_attrs.items()},
            )
        return out

    def get_platform_catalog_counts(self) -> PlatformCatalogCounts:
        prod_agg = ProductModel.objects.aggregate(
            active=models.Count(
                "id",
                filter=models.Q(status=ProductStatus.ACTIVE.value),
            ),
            draft=models.Count(
                "id",
                filter=models.Q(status=ProductStatus.DRAFT.value),
            ),
            archived=models.Count(
                "id",
                filter=models.Q(status=ProductStatus.ARCHIVED.value),
            ),
        )
        active_cats = CategoryModel.objects.filter(is_active=True).count()
        return PlatformCatalogCounts(
            active_products=int(prod_agg["active"] or 0),
            draft_products=int(prod_agg["draft"] or 0),
            archived_products=int(prod_agg["archived"] or 0),
            active_categories=int(active_cats),
        )

    def bulk_create_products_with_skus(
        self,
        specs: tuple[BulkProductSpec, ...],
    ) -> tuple[int, tuple[CreatedSkuRef, ...]]:
        if not specs:
            return (0, ())
        product_models = [
            ProductModel(
                store_id=p.store_id,
                category_id=p.category_id,
                name=p.name,
                slug=p.slug,
                description=p.description,
                status=p.status.value,
                min_price_satang=min(s.price_satang for s in p.skus),
            )
            for p in specs
        ]
        created_products = ProductModel.objects.bulk_create(product_models, batch_size=500)

        sku_models: list[ProductSkuModel] = []
        meta_by_code: dict[str, tuple[UUID, str]] = {}
        for prod_rec, prod_spec in zip(created_products, specs, strict=True):
            for sku_spec in prod_spec.skus:
                sku_models.append(
                    ProductSkuModel(
                        product=prod_rec,
                        sku_code=sku_spec.sku_code,
                        price_satang=sku_spec.price_satang,
                        attributes=sku_spec.attributes,
                        is_active=True,
                    )
                )
                meta_by_code[sku_spec.sku_code] = (prod_spec.store_id, prod_spec.name)

        created_skus = ProductSkuModel.objects.bulk_create(sku_models, batch_size=500)
        refs = tuple(
            CreatedSkuRef(
                sku_id=rec.id,
                store_id=meta_by_code[rec.sku_code][0],
                sku_code=rec.sku_code,
                product_name=meta_by_code[rec.sku_code][1],
            )
            for rec in created_skus
        )
        return (len(created_products), refs)

    def add_product_image(
        self,
        *,
        product_id: UUID,
        file_path: str,
        alt_text: str,
        sort_order: int,
        is_primary: bool,
        content_type: str,
        byte_size: int,
        thumbnail_path: str,
    ) -> ProductImage:
        if is_primary:
            ProductImageModel.objects.filter(product_id=product_id, is_primary=True).update(
                is_primary=False
            )
        record = ProductImageModel.objects.create(
            product_id=product_id,
            file_path=file_path,
            alt_text=alt_text,
            sort_order=sort_order,
            is_primary=is_primary,
            content_type=content_type,
            byte_size=byte_size,
            thumbnail_path=thumbnail_path,
        )
        return CatalogMapper.image_to_domain(record)

    def delete_product_image(
        self,
        *,
        product_id: UUID,
        image_id: UUID,
    ) -> ProductImage | None:
        record = ProductImageModel.objects.filter(id=image_id, product_id=product_id).first()
        if record is None:
            return None
        image = CatalogMapper.image_to_domain(record)
        was_primary = bool(record.is_primary)
        record.delete()
        if was_primary:
            replacement = (
                ProductImageModel.objects.filter(product_id=product_id)
                .order_by("sort_order", "created_at")
                .first()
            )
            if replacement is not None:
                replacement.is_primary = True
                replacement.save(update_fields=["is_primary", "updated_at"])
        return image

    def get_catalog_facets(self, *, category_slug: str = "") -> CatalogFacets:
        slug_norm = category_slug.strip()
        facets = self._facets_cache.get_or_load(slug_norm, lambda: self._load_facets(slug_norm))
        assert facets is not None
        return facets

    @staticmethod
    def _load_facets(slug_norm: str) -> CatalogFacets:
        prod_qs = ProductModel.objects.filter(
            status=ProductStatus.ACTIVE.value,
            category__is_active=True,
        )
        if slug_norm:
            prod_qs = prod_qs.filter(category__slug=slug_norm)

        bounds = prod_qs.aggregate(
            min_p=models.Min("min_price_satang"),
            max_p=models.Max("min_price_satang"),
        )
        sku_attrs = ProductSkuModel.objects.filter(
            is_active=True,
            product__in=prod_qs,
        ).values_list("attributes", flat=True)

        bucket: dict[str, set[str]] = {}
        for raw_attr in sku_attrs:
            if not isinstance(raw_attr, dict):
                continue
            for key, val in raw_attr.items():
                k = str(key).strip()
                v = str(val).strip()
                if k and v:
                    bucket.setdefault(k, set()).add(v)

        return CatalogFacets(
            min_price_satang=int(bounds["min_p"] or 0),
            max_price_satang=int(bounds["max_p"] or 0),
            attributes=tuple(
                AttributeFacet(key=k, values=tuple(sorted(vals)[:20]))
                for k, vals in sorted(bucket.items())
            ),
        )

    def count_active_products_for_store(self, store_id: UUID) -> int:
        return int(
            ProductModel.objects.filter(
                store_id=store_id,
                status=ProductStatus.ACTIVE.value,
                category__is_active=True,
            ).count()
        )

    def autocomplete_active_products(
        self,
        *,
        term: str,
        limit: int = 6,
    ) -> tuple[AutocompleteSuggestion, ...]:
        cleaned = term.strip()
        if len(cleaned) < 2:
            return ()
        qs = (
            ProductModel.objects.select_related("category")
            .filter(status=ProductStatus.ACTIVE.value, category__is_active=True)
            .annotate(trgm_sim=TrigramWordSimilarity(cleaned, "name"))
            .filter(models.Q(name__icontains=cleaned) | models.Q(trgm_sim__gte=0.35))
            .order_by("-trgm_sim", "name")[: max(1, min(limit, 12))]
        )
        return tuple(
            AutocompleteSuggestion(
                id=rec.id,
                name=rec.name,
                slug=rec.slug,
                category_name=rec.category.name,
                min_price_satang=int(rec.min_price_satang),
            )
            for rec in qs
        )


class DjangoWishlistRepository:
    """PostgreSQL 18 repository for buyer wishlist items and back-in-stock subscribers."""

    @staticmethod
    def _to_domain(rec: WishlistItemModel) -> WishlistItem:
        return WishlistItem(
            id=rec.id,
            user_id=rec.user_id,
            product_id=rec.product_id,
            notify_back_in_stock=rec.notify_back_in_stock,
            created_at=rec.created_at,
        )

    def list_for_user(self, user_id: UUID) -> tuple[tuple[WishlistItem, Product], ...]:
        qs = (
            WishlistItemModel.objects.select_related("product", "product__category")
            .prefetch_related("product__skus", "product__images")
            .filter(
                user_id=user_id,
                product__status=ProductStatus.ACTIVE.value,
                product__category__is_active=True,
            )
            .order_by("-created_at")
        )
        return tuple((self._to_domain(r), CatalogMapper.product_to_domain(r.product)) for r in qs)

    def upsert_item(
        self,
        *,
        user_id: UUID,
        product_id: UUID,
        notify_back_in_stock: bool,
    ) -> WishlistItem:
        if not ProductModel.objects.filter(
            id=product_id,
            status=ProductStatus.ACTIVE.value,
        ).exists():
            raise ProductNotFoundError()
        rec, _ = WishlistItemModel.objects.update_or_create(
            user_id=user_id,
            product_id=product_id,
            defaults={"notify_back_in_stock": notify_back_in_stock},
        )
        return self._to_domain(rec)

    def remove_item(self, *, user_id: UUID, product_id: UUID) -> bool:
        deleted, _ = WishlistItemModel.objects.filter(
            user_id=user_id,
            product_id=product_id,
        ).delete()
        return bool(deleted > 0)

    def pop_back_in_stock_subscribers_for_sku(
        self,
        sku_id: UUID,
    ) -> tuple[str, tuple[UUID, ...]]:
        sku_rec = ProductSkuModel.objects.select_related("product").filter(id=sku_id).first()
        if sku_rec is None:
            return ("", ())
        slug = str(sku_rec.product.slug)
        entries = list(
            WishlistItemModel.objects.select_for_update()
            .filter(product_id=sku_rec.product_id, notify_back_in_stock=True)
            .values_list("id", "user_id")
        )
        if not entries:
            return (slug, ())
        entry_ids = [eid for eid, _ in entries]
        user_ids = tuple(uid for _, uid in entries)
        WishlistItemModel.objects.filter(id__in=entry_ids).update(notify_back_in_stock=False)
        return (slug, user_ids)

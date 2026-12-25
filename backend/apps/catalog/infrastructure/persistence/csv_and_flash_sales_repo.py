"""PostgreSQL 18 repositories for ProductImportJobModel and FlashSaleCampaign/Item."""

from dataclasses import asdict
from datetime import datetime
from uuid import UUID

from django.db import transaction
from django.db.models import F, Max

from apps.catalog.application.use_cases.csv_and_flash_sales import (
    CsvImportJobState,
    CsvRowError,
    FlashSaleItemResult,
    ProductImportJobResult,
)
from apps.catalog.domain.value_objects import ProductStatus
from apps.catalog.infrastructure.persistence.models import (
    FlashSaleCampaignModel,
    FlashSaleItemModel,
    ProductImportJobModel,
    ProductSkuModel,
)
from shared_kernel.domain.exceptions import ConflictDomainError, ValidationDomainError


class DjangoCsvImportJobRepository:
    """Persists seller bulk CSV import job status and row-level errors."""

    @staticmethod
    def _to_result(rec: ProductImportJobModel) -> ProductImportJobResult:
        raw_errs = rec.row_errors if isinstance(rec.row_errors, list) else []
        errs = tuple(
            CsvRowError(
                row_number=int(e.get("row_number", 0)),
                sku_code=str(e.get("sku_code", "")),
                error=str(e.get("error", "")),
            )
            for e in raw_errs
            if isinstance(e, dict)
        )
        return ProductImportJobResult(
            id=rec.id,
            filename=rec.filename,
            status=rec.status,
            total_rows=int(rec.total_rows),
            imported_count=int(rec.imported_count),
            failed_count=int(rec.failed_count),
            row_errors=errs,
            created_at=rec.created_at,
        )

    def create_job(
        self,
        *,
        store_id: UUID,
        actor_user_id: UUID,
        filename: str,
        total_rows: int,
        source_csv: str,
    ) -> UUID:
        rec = ProductImportJobModel.objects.create(
            store_id=store_id,
            actor_user_id=actor_user_id,
            filename=filename,
            status="pending",
            total_rows=total_rows,
            source_csv=source_csv,
        )
        return UUID(str(rec.id))

    def get_job(self, job_id: UUID) -> ProductImportJobResult:
        return self._to_result(ProductImportJobModel.objects.get(id=job_id))

    def get_source_csv(self, job_id: UUID) -> str:
        return (
            ProductImportJobModel.objects.filter(id=job_id)
            .values_list("source_csv", flat=True)
            .first()
            or ""
        )

    def lock_job(self, job_id: UUID) -> CsvImportJobState | None:
        rec = (
            ProductImportJobModel.objects.select_for_update()
            .defer("source_csv")
            .filter(id=job_id)
            .first()
        )
        if rec is None:
            return None
        return CsvImportJobState(
            actor_user_id=rec.actor_user_id,
            is_finished=rec.status in {"completed", "failed"},
            imported_count=int(rec.imported_count),
            failed_count=int(rec.failed_count),
        )

    def record_row(self, *, job_id: UUID, error: CsvRowError | None) -> None:
        rec = ProductImportJobModel.objects.defer("source_csv").get(id=job_id)
        rec.status = "running"
        if error is None:
            rec.imported_count += 1
        else:
            rec.failed_count += 1
            rec.row_errors = [*rec.row_errors, asdict(error)]
        rec.save(
            update_fields=["status", "imported_count", "failed_count", "row_errors", "updated_at"]
        )

    def finish_job(self, *, job_id: UUID, status: str) -> None:
        rec = ProductImportJobModel.objects.get(id=job_id)
        rec.status = status
        rec.source_csv = ""
        rec.save(update_fields=["status", "source_csv", "updated_at"])

    def list_stalled_job_ids(
        self, *, idle_since: datetime, created_after: datetime
    ) -> tuple[UUID, ...]:
        return tuple(
            ProductImportJobModel.objects.filter(
                status__in=["pending", "running"],
                updated_at__lt=idle_since,
                created_at__gt=created_after,
            )
            .exclude(source_csv="")
            .order_by("created_at")
            .values_list("id", flat=True)[:50]
        )

    def list_jobs_for_store(self, store_id: UUID) -> tuple[ProductImportJobResult, ...]:
        qs = ProductImportJobModel.objects.filter(store_id=store_id).order_by("-created_at")[:20]
        return tuple(self._to_result(r) for r in qs)


class DjangoFlashSaleRepository:
    """Persists time-windowed FlashSaleCampaign & FlashSaleItem records."""

    @staticmethod
    def _to_item_result(rec: FlashSaleItemModel) -> FlashSaleItemResult:
        orig = max(1, int(rec.original_price_satang))
        sale = int(rec.sale_price_satang)
        pct = max(0, min(95, round(((orig - sale) / orig) * 100)))
        quota = int(rec.quota_limit)
        sold = int(rec.sold_count)
        return FlashSaleItemResult(
            id=rec.id,
            campaign_id=rec.campaign_id,
            campaign_name=rec.campaign.name,
            product_id=rec.product_id,
            product_name=rec.product.name,
            product_slug=rec.product.slug,
            sku_id=rec.sku_id,
            sku_code=rec.sku.sku_code,
            original_price_satang=orig,
            sale_price_satang=sale,
            discount_percent=pct,
            quota_limit=quota,
            sold_count=sold,
            remaining_quota=max(0, quota - sold),
            per_user_limit=int(rec.per_user_limit),
            starts_at=rec.campaign.starts_at,
            ends_at=rec.campaign.ends_at,
        )

    def list_active_items(self, *, now: datetime) -> tuple[FlashSaleItemResult, ...]:
        qs = (
            FlashSaleItemModel.objects.select_related("campaign", "product", "sku")
            .filter(
                campaign__is_active=True,
                campaign__starts_at__lte=now,
                campaign__ends_at__gt=now,
                product__status=ProductStatus.ACTIVE.value,
                sku__is_active=True,
            )
            .order_by("sale_price_satang")[:12]
        )
        return tuple(self._to_item_result(r) for r in qs)

    def get_active_sale_price_map(self, *, sku_ids: set[UUID], now: datetime) -> dict[UUID, int]:
        if not sku_ids:
            return {}
        rows = FlashSaleItemModel.objects.filter(
            sku_id__in=sku_ids,
            campaign__is_active=True,
            campaign__starts_at__lte=now,
            campaign__ends_at__gt=now,
        ).values_list("sku_id", "sale_price_satang", "sold_count", "quota_limit")
        out: dict[UUID, int] = {}
        for sid, sale_price, sold, quota in rows:
            if int(sold) < int(quota):
                existing = out.get(sid)
                if existing is None or int(sale_price) < existing:
                    out[sid] = int(sale_price)
        return out

    def get_highest_sale_price_map(
        self, *, sku_ids: set[UUID], now: datetime
    ) -> dict[UUID, int]:
        return dict(
            FlashSaleItemModel.objects.filter(
                sku_id__in=sku_ids, campaign__is_active=True, campaign__ends_at__gt=now
            )
            .order_by()
            .values_list("sku_id")
            .annotate(highest=Max("sale_price_satang"))
        )

    def create_campaign_with_items(
        self,
        *,
        name: str,
        starts_at: datetime,
        ends_at: datetime,
        items: tuple[tuple[UUID, int, int, int], ...],
    ) -> tuple[FlashSaleItemResult, ...]:
        with transaction.atomic():
            campaign = FlashSaleCampaignModel.objects.create(
                name=name,
                starts_at=starts_at,
                ends_at=ends_at,
                is_active=True,
            )
            created_ids: list[UUID] = []
            for sku_id, sale_price_satang, quota_limit, per_user_limit in items:
                # Locked, so the regular price can't drop below the sale price meanwhile
                sku = (
                    ProductSkuModel.objects.select_for_update(of=("self",))
                    .select_related("product")
                    .filter(id=sku_id)
                    .first()
                )
                if sku is None:
                    raise ValidationDomainError(f"SKU '{sku_id}' was not found.")
                if sale_price_satang >= int(sku.price_satang):
                    raise ValidationDomainError(
                        f"Flash sale price must be lower than regular price for {sku.sku_code}."
                    )
                rec = FlashSaleItemModel.objects.create(
                    campaign=campaign,
                    product=sku.product,
                    sku=sku,
                    original_price_satang=int(sku.price_satang),
                    sale_price_satang=sale_price_satang,
                    quota_limit=quota_limit,
                    sold_count=0,
                    per_user_limit=per_user_limit,
                )
                created_ids.append(rec.id)

            reloaded = FlashSaleItemModel.objects.select_related(
                "campaign", "product", "sku"
            ).filter(id__in=created_ids)
            return tuple(self._to_item_result(r) for r in reloaded)

    def claim_flash_quota_db(
        self,
        *,
        sku_id: UUID,
        quantity: int,
        now: datetime,
    ) -> tuple[UUID, int, int] | None:
        rec = (
            FlashSaleItemModel.objects.select_for_update()
            .filter(
                sku_id=sku_id,
                campaign__is_active=True,
                campaign__starts_at__lte=now,
                campaign__ends_at__gt=now,
            )
            .order_by("sale_price_satang")
            .first()
        )
        if rec is None:
            return None
        prev_sold = int(rec.sold_count)
        if quantity > int(rec.per_user_limit):
            raise ConflictDomainError(
                f"Flash sale purchase limit is {rec.per_user_limit} units per order."
            )
        if prev_sold + quantity > int(rec.quota_limit):
            raise ConflictDomainError("Flash sale quota for this SKU has sold out.")
        rec.sold_count = prev_sold + quantity
        rec.save(update_fields=["sold_count", "updated_at"])
        return (rec.id, int(rec.quota_limit), prev_sold)

    def release_flash_quota_db(self, *, flash_item_id: UUID, quantity: int) -> None:
        FlashSaleItemModel.objects.filter(id=flash_item_id, sold_count__gte=quantity).update(
            sold_count=F("sold_count") - quantity
        )

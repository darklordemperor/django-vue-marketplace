"""Pure application DTOs, ports, and use cases for CSV Bulk Import/Export & Flash Sales."""

import csv
import io
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from apps.catalog.application.dto import CreateSellerProductCommand, CreateSkuInput
from apps.catalog.application.ports import CatalogVendorPort
from apps.catalog.application.use_cases.create_product import CreateSellerProductUseCase
from apps.catalog.domain.repositories import CatalogRepository
from shared_kernel.domain.exceptions import ConflictDomainError, DomainError, ValidationDomainError


@dataclass(frozen=True, slots=True)
class CsvRowError:
    """Row-level CSV validation failure."""

    row_number: int
    sku_code: str
    error: str


@dataclass(frozen=True, slots=True)
class ProductImportJobResult:
    """Wire-ready seller CSV import job status & row error summary."""

    id: UUID
    filename: str
    status: str
    total_rows: int
    imported_count: int
    failed_count: int
    row_errors: tuple[CsvRowError, ...]
    created_at: datetime


@dataclass(frozen=True, slots=True)
class FlashSaleItemResult:
    """Active flash sale SKU deal with countdown window and remaining quota."""

    id: UUID
    campaign_id: UUID
    campaign_name: str
    product_id: UUID
    product_name: str
    product_slug: str
    sku_id: UUID
    sku_code: str
    original_price_satang: int
    sale_price_satang: int
    discount_percent: int
    quota_limit: int
    sold_count: int
    remaining_quota: int
    per_user_limit: int
    starts_at: datetime
    ends_at: datetime


class CsvImportJobRepositoryPort(Protocol):
    """Persistence contract for ProductImportJob records."""

    def create_job(
        self,
        *,
        store_id: UUID,
        actor_user_id: UUID,
        filename: str,
        total_rows: int,
    ) -> UUID: ...

    def finish_job(
        self,
        *,
        job_id: UUID,
        status: str,
        imported_count: int,
        failed_count: int,
        row_errors: list[dict[str, object]],
    ) -> ProductImportJobResult: ...

    def list_jobs_for_store(self, store_id: UUID) -> tuple[ProductImportJobResult, ...]: ...


class FlashSaleRepositoryPort(Protocol):
    """Persistence contract for FlashSaleCampaign and FlashSaleItem records."""

    def list_active_items(self, *, now: datetime) -> tuple[FlashSaleItemResult, ...]: ...

    def get_active_sale_price_map(
        self, *, sku_ids: set[UUID], now: datetime
    ) -> dict[UUID, int]: ...

    def create_campaign_with_items(
        self,
        *,
        name: str,
        starts_at: datetime,
        ends_at: datetime,
        items: tuple[tuple[UUID, int, int, int], ...],
    ) -> tuple[FlashSaleItemResult, ...]: ...

    def claim_flash_quota_db(
        self,
        *,
        sku_id: UUID,
        quantity: int,
        now: datetime,
    ) -> tuple[UUID, int, int] | None: ...

    def release_flash_quota_db(self, *, flash_item_id: UUID, quantity: int) -> None: ...


class FlashSaleQuotaGatePort(Protocol):
    """Redis atomic pre-check gate preventing overselling during flash sale spikes."""

    def try_claim_quota(
        self,
        *,
        flash_item_id: UUID,
        quantity: int,
        quota_limit: int,
        current_db_sold: int,
    ) -> bool: ...

    def release_quota(self, *, flash_item_id: UUID, quantity: int) -> None: ...


class BulkImportSellerCsvUseCase:
    """Validates and imports seller products/SKUs from a CSV payload with row-level reporting."""

    def __init__(
        self,
        *,
        vendor_port: CatalogVendorPort,
        catalog_repo: CatalogRepository,
        import_repo: CsvImportJobRepositoryPort,
        create_product_uc: CreateSellerProductUseCase,
    ) -> None:
        self._vendor_port = vendor_port
        self._catalog_repo = catalog_repo
        self._import_repo = import_repo
        self._create_product_uc = create_product_uc

    def execute(
        self,
        *,
        actor_user_id: UUID,
        filename: str,
        csv_text: str,
    ) -> ProductImportJobResult:
        store = self._vendor_port.require_approved_store(actor_user_id)
        reader = csv.DictReader(io.StringIO(csv_text.strip()))
        rows = list(reader)
        if not rows:
            raise ValidationDomainError("CSV file contains no product rows.")
        if len(rows) > 200:
            raise ValidationDomainError("Maximum 200 rows per CSV import batch.")

        categories = {c.slug: c.id for c in self._catalog_repo.list_active_categories()}
        job_id = self._import_repo.create_job(
            store_id=store.store_id,
            actor_user_id=actor_user_id,
            filename=filename[:255] or "import.csv",
            total_rows=len(rows),
        )

        imported = 0
        row_errors: list[dict[str, object]] = []

        for idx, raw in enumerate(rows, start=2):
            sku_code = str(raw.get("sku_code") or "").strip().upper()
            try:
                name = str(raw.get("name") or "").strip()
                cat_slug = str(raw.get("category_slug") or "").strip().lower()
                if cat_slug not in categories:
                    raise ValidationDomainError(f"Unknown category_slug '{cat_slug}'.")
                price_thb = float(str(raw.get("price_thb") or "0").strip())
                price_satang = round(price_thb * 100)
                if price_satang <= 0:
                    raise ValidationDomainError("price_thb must be greater than 0.")
                initial_stock = int(str(raw.get("initial_stock") or "0").strip())
                description = str(raw.get("description") or "").strip()

                attrs: dict[str, str] = {}
                raw_attrs = str(raw.get("attributes") or "").strip()
                if raw_attrs:
                    for pair in raw_attrs.split(";"):
                        if "=" in pair:
                            k, v = pair.split("=", 1)
                            if k.strip() and v.strip():
                                attrs[k.strip()] = v.strip()

                self._create_product_uc.execute(
                    CreateSellerProductCommand(
                        actor_user_id=actor_user_id,
                        category_id=categories[cat_slug],
                        name=name,
                        slug=None,
                        description=description,
                        publish_immediately=True,
                        skus=(
                            CreateSkuInput(
                                sku_code=sku_code,
                                price_satang=price_satang,
                                initial_stock=max(0, initial_stock),
                                attributes=attrs,
                            ),
                        ),
                    )
                )
                imported += 1
            except (DomainError, ValueError) as exc:
                row_errors.append(
                    {"row_number": idx, "sku_code": sku_code, "error": str(exc)}
                )

        final_status = "failed" if imported == 0 and row_errors else "completed"
        return self._import_repo.finish_job(
            job_id=job_id,
            status=final_status,
            imported_count=imported,
            failed_count=len(row_errors),
            row_errors=row_errors,
        )


class ListSellerImportJobsQuery:
    """Lists recent bulk CSV import jobs for the authenticated seller's store."""

    def __init__(
        self,
        *,
        vendor_port: CatalogVendorPort,
        import_repo: CsvImportJobRepositoryPort,
    ) -> None:
        self._vendor_port = vendor_port
        self._import_repo = import_repo

    def execute(self, actor_user_id: UUID) -> tuple[ProductImportJobResult, ...]:
        store = self._vendor_port.require_approved_store(actor_user_id)
        return self._import_repo.list_jobs_for_store(store.store_id)


class ListActiveFlashSalesQuery:
    """Public query returning currently running time-windowed flash sale deals."""

    def __init__(self, *, flash_repo: FlashSaleRepositoryPort) -> None:
        self._repo = flash_repo

    def execute(self) -> tuple[FlashSaleItemResult, ...]:
        return self._repo.list_active_items(now=datetime.now(UTC))


class CreateFlashSaleCampaignUseCase:
    """Admin use case creating a time-windowed flash sale campaign for selected SKUs."""

    def __init__(self, *, flash_repo: FlashSaleRepositoryPort) -> None:
        self._repo = flash_repo

    def execute(
        self,
        *,
        name: str,
        starts_at: datetime,
        ends_at: datetime,
        items: tuple[tuple[UUID, int, int, int], ...],
    ) -> tuple[FlashSaleItemResult, ...]:
        if ends_at <= starts_at:
            raise ValidationDomainError("Flash sale ends_at must be after starts_at.")
        if not items:
            raise ValidationDomainError("Flash sale campaign requires at least 1 SKU item.")
        return self._repo.create_campaign_with_items(
            name=name.strip(),
            starts_at=starts_at,
            ends_at=ends_at,
            items=items,
        )


class ClaimFlashSaleQuotaUseCase:
    """Applies Redis atomic pre-check gate then PostgreSQL row-locked sold_count increment."""

    def __init__(
        self,
        *,
        flash_repo: FlashSaleRepositoryPort,
        quota_gate: FlashSaleQuotaGatePort,
    ) -> None:
        self._repo = flash_repo
        self._gate = quota_gate

    def execute(self, *, sku_id: UUID, quantity: int) -> UUID | None:
        now = datetime.now(UTC)
        claimed = self._repo.claim_flash_quota_db(sku_id=sku_id, quantity=quantity, now=now)
        if claimed is None:
            return None
        flash_item_id, quota_limit, prev_sold = claimed
        allowed = self._gate.try_claim_quota(
            flash_item_id=flash_item_id,
            quantity=quantity,
            quota_limit=quota_limit,
            current_db_sold=prev_sold,
        )
        if not allowed:
            raise ConflictDomainError("Flash sale quota for this SKU has sold out.")
        return flash_item_id


class ReleaseFlashSaleQuotaUseCase:
    """Gives quota back to a flash-sale item when its order is cancelled before shipping."""

    def __init__(
        self,
        *,
        flash_repo: FlashSaleRepositoryPort,
        quota_gate: FlashSaleQuotaGatePort,
    ) -> None:
        self._repo = flash_repo
        self._gate = quota_gate

    def execute(self, *, flash_item_id: UUID, quantity: int) -> None:
        self._repo.release_flash_quota_db(flash_item_id=flash_item_id, quantity=quantity)
        self._gate.release_quota(flash_item_id=flash_item_id, quantity=quantity)

"""Pure application DTOs, ports, and use cases for CSV Bulk Import/Export & Flash Sales."""

import csv
import io
import logging
import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import UUID

from apps.catalog.application.dto import CreateSellerProductCommand, CreateSkuInput
from apps.catalog.application.ports import CatalogVendorPort
from apps.catalog.application.use_cases.create_product import CreateSellerProductUseCase
from apps.catalog.domain.repositories import CatalogRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ConflictDomainError, DomainError, ValidationDomainError

logger = logging.getLogger(__name__)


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


@dataclass(frozen=True, slots=True)
class CsvImportJobState:
    """Progress of an import job, read while holding its row lock."""

    actor_user_id: UUID
    is_finished: bool
    imported_count: int
    failed_count: int

    @property
    def processed_rows(self) -> int:
        return self.imported_count + self.failed_count


class CsvImportJobRepositoryPort(Protocol):
    """Persistence contract for ProductImportJob records."""

    def create_job(
        self,
        *,
        store_id: UUID,
        actor_user_id: UUID,
        filename: str,
        total_rows: int,
        source_csv: str,
    ) -> UUID: ...

    def get_job(self, job_id: UUID) -> ProductImportJobResult: ...

    def get_source_csv(self, job_id: UUID) -> str: ...

    def lock_job(self, job_id: UUID) -> CsvImportJobState | None: ...

    def record_row(self, *, job_id: UUID, error: CsvRowError | None) -> None:
        """Count one processed row: imported when `error` is None, failed otherwise."""
        ...

    def finish_job(self, *, job_id: UUID, status: str) -> None: ...

    def list_stalled_job_ids(
        self, *, idle_since: datetime, created_after: datetime
    ) -> tuple[UUID, ...]: ...

    def list_jobs_for_store(self, store_id: UUID) -> tuple[ProductImportJobResult, ...]: ...


class CsvImportQueuePort(Protocol):
    """Hands a saved import job to a background worker."""

    def queue_import(self, job_id: UUID) -> None: ...


class FlashSaleRepositoryPort(Protocol):
    """Persistence contract for FlashSaleCampaign and FlashSaleItem records."""

    def list_active_items(self, *, now: datetime) -> tuple[FlashSaleItemResult, ...]: ...

    def get_active_sale_price_map(
        self, *, sku_ids: set[UUID], now: datetime
    ) -> dict[UUID, int]: ...

    def get_highest_sale_price_map(
        self, *, sku_ids: set[UUID], now: datetime
    ) -> dict[UUID, int]:
        """The highest price in any running or planned sale, per SKU."""
        ...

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


def _parse_rows(csv_text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(csv_text.strip())))


class StartSellerCsvImportUseCase:
    """Saves a CSV as an import job and hands it to a background worker."""

    def __init__(
        self,
        *,
        vendor_port: CatalogVendorPort,
        import_repo: CsvImportJobRepositoryPort,
        import_queue: CsvImportQueuePort,
    ) -> None:
        self._vendor_port = vendor_port
        self._import_repo = import_repo
        self._import_queue = import_queue

    def execute(
        self,
        *,
        actor_user_id: UUID,
        filename: str,
        csv_text: str,
    ) -> ProductImportJobResult:
        store = self._vendor_port.require_approved_store(actor_user_id)
        # PostgreSQL text cannot hold NUL characters
        csv_text = csv_text.replace("\x00", "")
        rows = _parse_rows(csv_text)
        if not rows:
            raise ValidationDomainError("CSV file contains no product rows.")
        if len(rows) > 200:
            raise ValidationDomainError("Maximum 200 rows per CSV import batch.")

        job_id = self._import_repo.create_job(
            store_id=store.store_id,
            actor_user_id=actor_user_id,
            filename=filename[:255] or "import.csv",
            total_rows=len(rows),
            source_csv=csv_text,
        )
        self._import_queue.queue_import(job_id)
        return self._import_repo.get_job(job_id)


class ProcessSellerCsvImportUseCase:
    """Imports a saved job row by row in a worker.

    Each product is saved in the same transaction as the job's progress, so a run that is
    interrupted, repeated, or started twice imports every row exactly once.
    """

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        catalog_repo: CatalogRepository,
        import_repo: CsvImportJobRepositoryPort,
        create_product_uc: CreateSellerProductUseCase,
    ) -> None:
        self._uow = uow
        self._catalog_repo = catalog_repo
        self._import_repo = import_repo
        self._create_product_uc = create_product_uc

    def execute(self, job_id: UUID) -> None:
        rows = _parse_rows(self._import_repo.get_source_csv(job_id))
        categories = {c.slug: c.id for c in self._catalog_repo.list_active_categories()}
        while self._process_next_row(job_id, rows, categories):
            pass

    def _process_next_row(
        self, job_id: UUID, rows: list[dict[str, str]], categories: dict[str, UUID]
    ) -> bool:
        with self._uow:
            job = self._import_repo.lock_job(job_id)
            if job is None or job.is_finished:
                return False
            index = job.processed_rows
            if index >= len(rows):
                status = "failed" if job.imported_count == 0 else "completed"
                self._import_repo.finish_job(job_id=job_id, status=status)
                return False
            error = self._import_row(rows[index], job.actor_user_id, categories)
            self._import_repo.record_row(
                job_id=job_id,
                error=None
                if error is None
                else CsvRowError(
                    # The header is row 1
                    row_number=index + 2,
                    sku_code=_sku_code(rows[index]),
                    error=error,
                ),
            )
            return True

    def _import_row(
        self, raw: dict[str, str], actor_user_id: UUID, categories: dict[str, UUID]
    ) -> str | None:
        """Create the row's product and return None, or return why it was refused."""
        try:
            self._create_product_uc.execute(_row_to_command(raw, actor_user_id, categories))
        except (DomainError, ValueError) as exc:
            return str(exc)
        except Exception:
            # One unexpected row must not block the rows after it
            logger.exception("CSV import row failed unexpectedly")
            return "This row could not be imported. Check its values."
        return None


class RequeueStalledCsvImportsUseCase:
    """Restarts imports that stopped making progress, for example after a worker crash."""

    IDLE_FOR = timedelta(minutes=2)
    GIVE_UP_AFTER = timedelta(days=1)

    def __init__(
        self,
        *,
        import_repo: CsvImportJobRepositoryPort,
        import_queue: CsvImportQueuePort,
    ) -> None:
        self._import_repo = import_repo
        self._import_queue = import_queue

    def execute(self) -> int:
        now = datetime.now(UTC)
        job_ids = self._import_repo.list_stalled_job_ids(
            idle_since=now - self.IDLE_FOR,
            created_after=now - self.GIVE_UP_AFTER,
        )
        for job_id in job_ids:
            self._import_queue.queue_import(job_id)
        return len(job_ids)


def _sku_code(raw: dict[str, str]) -> str:
    return str(raw.get("sku_code") or "").strip().upper()


def _row_to_command(
    raw: dict[str, str], actor_user_id: UUID, categories: dict[str, UUID]
) -> CreateSellerProductCommand:
    cat_slug = str(raw.get("category_slug") or "").strip().lower()
    if cat_slug not in categories:
        raise ValidationDomainError(f"Unknown category_slug '{cat_slug}'.")
    price_thb = float(str(raw.get("price_thb") or "0").strip())
    if not math.isfinite(price_thb) or round(price_thb * 100) <= 0:
        raise ValidationDomainError("price_thb must be greater than 0.")
    initial_stock = int(str(raw.get("initial_stock") or "0").strip())

    attrs: dict[str, str] = {}
    for pair in str(raw.get("attributes") or "").split(";"):
        key, separator, value = pair.partition("=")
        if separator and key.strip() and value.strip():
            attrs[key.strip()] = value.strip()

    return CreateSellerProductCommand(
        actor_user_id=actor_user_id,
        category_id=categories[cat_slug],
        name=str(raw.get("name") or "").strip(),
        slug=None,
        description=str(raw.get("description") or "").strip(),
        publish_immediately=True,
        skus=(
            CreateSkuInput(
                sku_code=_sku_code(raw),
                price_satang=round(price_thb * 100),
                initial_stock=max(0, initial_stock),
                attributes=attrs,
            ),
        ),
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

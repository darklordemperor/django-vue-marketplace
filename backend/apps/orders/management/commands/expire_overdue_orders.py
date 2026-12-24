"""CLI command: uv run python manage.py expire_overdue_orders."""

from typing import Any

from django.core.management.base import BaseCommand, CommandParser

from apps.orders.container import OrdersContainer


class Command(BaseCommand):
    """Sweeps expired unpaid orders and releases their reserved SKU inventory."""

    help = "Cancel overdue unpaid orders and release their stock reservations."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Maximum overdue orders to process in one sweep (default: 100).",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        limit = int(options.get("limit", 100))
        result = OrdersContainer.expire_overdue_orders_use_case().execute(batch_limit=limit)
        self.stdout.write(
            self.style.SUCCESS(
                f"Expired {result.expired_count} overdue unpaid orders: "
                f"{', '.join(result.expired_order_numbers) or 'none'}"
            )
        )

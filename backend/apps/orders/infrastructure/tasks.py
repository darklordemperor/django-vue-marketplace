"""Celery background tasks for orders bounded context."""

from celery import shared_task

from apps.orders.container import OrdersContainer


@shared_task(name="orders.expire_overdue_orders")
def expire_overdue_orders_task(batch_limit: int = 100) -> dict[str, object]:
    """Periodic Celery task sweeping expired unpaid reservations."""
    result = OrdersContainer.expire_overdue_orders_use_case().execute(
        batch_limit=batch_limit
    )
    return {
        "expired_count": result.expired_count,
        "expired_order_numbers": list(result.expired_order_numbers),
    }

"""Deletes old rows a few at a time."""

from django.db import models


def delete_in_batches(rows: models.QuerySet[models.Model], *, batch_size: int = 1_000) -> int:
    """Delete `rows` in short transactions, so nobody waits long for a lock."""
    total = 0
    while True:
        ids = list(rows.order_by("pk").values_list("pk", flat=True)[:batch_size])
        if not ids:
            return total
        rows.model._default_manager.filter(pk__in=ids).delete()
        total += len(ids)

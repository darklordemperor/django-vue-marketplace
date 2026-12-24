"""PostgreSQL 18 base ORM model with native UUIDv7 and timestamptz."""

import uuid

from django.db import models
from django.db.models.expressions import Func


class PostgresUUIDv7(Func):
    """PostgreSQL 18 native uuidv7() SQL function expression."""

    function = "uuidv7"
    output_field = models.UUIDField()


class UUIDv7TimestampedModel(models.Model):
    """Abstract base ORM model leveraging Python 3.14 uuid7 + PG18 uuidv7()."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid7,
        db_default=PostgresUUIDv7(),
        editable=False,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

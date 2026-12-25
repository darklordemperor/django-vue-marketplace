"""Redis 8 atomic quota gate for high-concurrency Flash Sale bursts."""

from uuid import UUID

from django.core.cache import cache


class RedisFlashSaleQuotaGate:
    """Atomic pre-check counter backed by Redis INCR/DECR before PostgreSQL row locking."""

    KEY_PREFIX = "flash_sale:quota:v1:"
    TTL_SECONDS = 86_400

    def try_claim_quota(
        self,
        *,
        flash_item_id: UUID,
        quantity: int,
        quota_limit: int,
        current_db_sold: int,
    ) -> bool:
        if quantity <= 0:
            return False
        key = f"{self.KEY_PREFIX}{flash_item_id}"
        # Initialize counter atomically if missing (add() is Redis SET NX)
        cache.add(key, current_db_sold, timeout=self.TTL_SECONDS)
        try:
            new_total = int(cache.incr(key, quantity))
        except ValueError:
            cache.set(key, current_db_sold, timeout=self.TTL_SECONDS)
            new_total = int(cache.incr(key, quantity))

        if new_total > quota_limit:
            if current_db_sold + quantity <= quota_limit:
                # The counter is ahead of the database: an earlier checkout raised it and was
                # then rolled back. The caller holds the row lock, so the database count is right.
                cache.set(key, current_db_sold + quantity, timeout=self.TTL_SECONDS)
                return True
            cache.decr(key, quantity)
            return False
        return True

    def release_quota(self, *, flash_item_id: UUID, quantity: int) -> None:
        if quantity <= 0:
            return
        key = f"{self.KEY_PREFIX}{flash_item_id}"
        if cache.get(key) is not None:
            cache.decr(key, quantity)

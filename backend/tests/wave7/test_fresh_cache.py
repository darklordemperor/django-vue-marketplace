"""Cached pages never keep data that was read before a change was saved."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.vendors.infrastructure.persistence.repositories import DjangoVendorRepository
from tests.wave6.conftest import Market

STORE_PAGE = "/api/v1/vendors/stores/alpha-store/"


def _visit_store() -> int:
    """A visitor on another database connection, so it can't see unsaved changes."""

    def visit() -> int:
        try:
            return int(APIClient().get(STORE_PAGE).status_code)
        finally:
            connection.close()

    with ThreadPoolExecutor(1) as pool:
        return pool.submit(visit).result(20)


@pytest.mark.django_db(transaction=True)
def test_a_visit_during_a_suspension_does_not_keep_the_store_page_alive(market: Market) -> None:
    assert _visit_store() == 200
    repo = DjangoVendorRepository()
    store = repo.get_approved_by_slug("alpha-store")
    assert store is not None

    with transaction.atomic():
        repo.save_status(store.suspend("Fake products"))
        assert _visit_store() == 200, "not saved yet, so the page is still public"

    assert _visit_store() == 404

"""Product lists use a small copy of the picture, the product page the full one."""

from pathlib import Path
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from pytest_django import Settings
from rest_framework.test import APIClient

from tests.wave1.test_wave1_media_facets_storefront import VALID_PNG_BYTES
from tests.wave6.conftest import Market

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def media(settings: Settings, tmp_path: Path) -> Path:
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


def _files(media: Path) -> int:
    return sum(1 for p in media.rglob("*") if p.is_file())


def _product() -> dict[str, Any]:
    product: dict[str, Any] = (
        APIClient().get("/api/v1/catalog/products/?q=Alpha").json()["items"][0]
    )
    return product


def _upload(market: Market, thumbnail: bytes | None) -> Any:
    files = {"image": SimpleUploadedFile("full.png", VALID_PNG_BYTES + b"full")}
    if thumbnail is not None:
        files["thumbnail"] = SimpleUploadedFile("small.png", thumbnail)
    return market.sellers["alpha"].post(
        f"/api/v1/catalog/seller/products/{_product()['id']}/images/", files, format="multipart"
    )


def test_lists_show_the_small_copy_and_deleting_removes_both_files(
    market: Market, media: Path
) -> None:
    uploaded = _upload(market, VALID_PNG_BYTES)
    assert uploaded.status_code == 201, uploaded.content
    image = uploaded.json()
    assert image["url"] != image["thumbnail_url"]

    product = _product()
    assert product["primary_image_url"] == image["thumbnail_url"]
    detail = APIClient().get(f"/api/v1/catalog/products/{product['slug']}/").json()
    assert detail["images"][0]["url"] == image["url"]

    assert _files(media) == 2
    gone = market.sellers["alpha"].delete(
        f"/api/v1/catalog/seller/products/{product['id']}/images/{image['id']}/"
    )
    assert gone.status_code == 204
    assert _files(media) == 0


def test_without_a_small_copy_lists_show_the_full_picture(market: Market) -> None:
    image = _upload(market, None).json()
    assert _product()["primary_image_url"] == image["url"] == image["thumbnail_url"]


@pytest.mark.parametrize(
    "bad", [b"not a picture", VALID_PNG_BYTES + b"0" * 300 * 1024], ids=["text", "too big"]
)
def test_a_bad_small_copy_is_refused_and_leaves_no_files(
    market: Market, media: Path, bad: bytes
) -> None:
    assert _upload(market, bad).status_code == 400
    assert _files(media) == 0

"""Local filesystem media storage adapter with pure-Python magic-byte image validation."""

from pathlib import Path
from uuid import UUID, uuid4

from django.conf import settings

from apps.catalog.application.ports import StoredMediaFile
from shared_kernel.domain.exceptions import ValidationDomainError

MAX_PRODUCT_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_THUMBNAIL_BYTES = 300 * 1024


def _detect_image_format(raw_bytes: bytes) -> tuple[str, str]:
    """Validate binary image header magic bytes without requiring external C extensions."""
    if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return ("image/png", ".png")
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        return ("image/jpeg", ".jpg")
    if len(raw_bytes) >= 12 and raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        return ("image/webp", ".webp")
    raise ValidationDomainError(
        "Unsupported image file. Only valid PNG, JPEG, or WebP images are allowed."
    )


class LocalMediaStorageAdapter:
    """Stores validated product gallery images under settings.MEDIA_ROOT."""

    def save_product_image(
        self,
        *,
        product_id: UUID,
        filename: str,
        raw_bytes: bytes,
        declared_content_type: str,
    ) -> StoredMediaFile:
        del filename, declared_content_type  # Trust verified binary signature, never client header
        if not raw_bytes:
            raise ValidationDomainError("Uploaded image file cannot be empty.")
        if len(raw_bytes) > MAX_PRODUCT_IMAGE_BYTES:
            raise ValidationDomainError("Uploaded image exceeds the 5 MB size limit.")

        content_type, rel_path = self._write(product_id, raw_bytes)
        return StoredMediaFile(
            file_path=rel_path,
            content_type=content_type,
            byte_size=len(raw_bytes),
        )

    def save_product_thumbnail(self, *, product_id: UUID, raw_bytes: bytes) -> str:
        if len(raw_bytes) > MAX_THUMBNAIL_BYTES:
            raise ValidationDomainError("The small copy of the image exceeds the 300 KB limit.")
        _, rel_path = self._write(product_id, raw_bytes)
        return rel_path

    @staticmethod
    def _write(product_id: UUID, raw_bytes: bytes) -> tuple[str, str]:
        """Returns the content type and the path below MEDIA_ROOT."""
        content_type, ext = _detect_image_format(raw_bytes)
        rel_path = f"products/{product_id}/{uuid4().hex}{ext}"
        full_path = Path(settings.MEDIA_ROOT) / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_bytes(raw_bytes)
        return content_type, rel_path

    def delete_file(self, file_path: str) -> None:
        if not file_path:
            return
        media_root = Path(settings.MEDIA_ROOT).resolve()
        candidate = (media_root / file_path).resolve()
        # Prevent path traversal outside MEDIA_ROOT
        if media_root not in candidate.parents:
            return
        if candidate.is_file():
            candidate.unlink()

    def build_public_url(self, file_path: str) -> str:
        prefix = str(settings.MEDIA_URL).strip("/")
        cleaned = file_path.lstrip("/")
        return f"/{prefix}/{cleaned}"

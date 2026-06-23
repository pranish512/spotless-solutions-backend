"""File storage utility.

Effective object-storage abstraction. Today writes to the local `attachment/`
directory; swap to S3 by replacing `_write_bytes` / `_delete_path` / `_public_url`.

Files are saved with UUID-based names to prevent collisions and path traversal.
Returned paths are relative POSIX strings (e.g. "attachment/images/services/abc.jpg")
so the same record renders the same URL whether served from disk or S3.
"""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_config
from app.core.logger import logger


BASE_DIR = Path(__file__).resolve().parents[2]  # spotless-solutions-backend/
ATTACHMENT_ROOT = BASE_DIR / "attachment"
ATTACHMENT_URL_PREFIX = "attachment"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
PDF_EXTENSIONS = {".pdf"}

MAX_IMAGE_BYTES = 5 * 1024 * 1024   # 5 MB
MAX_PDF_BYTES = 20 * 1024 * 1024    # 20 MB


def _ensure_safe_subdir(subdir: str) -> str:
    """Reject paths attempting traversal or absolute references."""
    if not subdir or ".." in subdir.split("/") or subdir.startswith("/"):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Invalid storage subdirectory",
        )
    return subdir.strip("/")


async def save_upload(
    file: UploadFile,
    subdir: str,
    allowed_extensions: set[str],
    max_bytes: int,
) -> tuple[str, str]:
    """Persist an UploadFile and return (relative_path, original_filename).

    Raises HTTPException for invalid type or oversized files.
    """
    subdir = _ensure_safe_subdir(subdir)
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{suffix}'. Allowed: {', '.join(sorted(allowed_extensions))}",
        )

    contents = await file.read()
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum allowed is {max_bytes // 1024 // 1024} MB.",
        )

    dest_dir = ATTACHMENT_ROOT / subdir
    dest_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{suffix}"
    dest_path = dest_dir / filename
    dest_path.write_bytes(contents)

    rel_path = f"{ATTACHMENT_URL_PREFIX}/{subdir}/{filename}"
    logger.info("Stored upload subdir=%s bytes=%d path=%s", subdir, len(contents), rel_path)
    return rel_path, file.filename or filename


def delete_upload(rel_path: str | None) -> None:
    """Best-effort delete; missing files or external URLs are ignored."""
    if not rel_path:
        return
    if rel_path.startswith(("http://", "https://")):
        return
    if not rel_path.startswith(f"{ATTACHMENT_URL_PREFIX}/"):
        logger.warning("Refusing to delete out-of-scope path: %s", rel_path)
        return
    abs_path = BASE_DIR / rel_path
    try:
        if abs_path.is_file():
            abs_path.unlink()
            logger.info("Deleted upload %s", rel_path)
    except OSError as exc:
        logger.warning("Failed to delete %s: %s", rel_path, exc)


def get_public_url(rel_path: str | None) -> str | None:
    """Convert a stored path into a browser-loadable URL.

    External URLs (http/https) and inline base64 data URLs are returned as-is.
    Local relative paths are prefixed with the configured app origin.
    """
    if not rel_path:
        return None
    if rel_path.startswith(("http://", "https://", "data:")):
        return rel_path
    config = get_config()
    host = config.app_host
    port = config.app_port
    origin = f"http://{host}:{port}"
    return f"{origin}/{rel_path.lstrip('/')}"

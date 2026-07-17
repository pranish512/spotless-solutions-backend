"""Shared multipart upload endpoint for admin image fields.

Any admin form that owns an image can POST here to save the file to disk
and receive a stable ``{path, url}`` pair. The record's JSON payload then
just carries the ``path`` string — no more base64 in the database.

The ``kind`` query param picks a per-module subdirectory so cleanup and
inspection are straightforward. Only recognized kinds are accepted, which
also blocks path-traversal by construction.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from app.auth.dependencies import get_current_user, require_permission
from app.models.models import AppRoleEnum, AppScreenEnum
from app.utils.responses import success_response
from app.utils.storage import (
    IMAGE_EXTENSIONS,
    MAX_IMAGE_BYTES,
    get_public_url,
    save_upload,
)


router = APIRouter(prefix="/admin/uploads")


# Kind → (subdirectory, screen that gates the upload). Screen is used only
# for staff (non-admin) — an admin can upload for any kind. Any kind not
# listed here is rejected, so callers can't invent arbitrary paths.
_KIND_MAP: dict[str, tuple[str, AppScreenEnum]] = {
    "products": ("images/products", AppScreenEnum.products),
    "services": ("images/services", AppScreenEnum.services),
    "categories": ("icons/categories", AppScreenEnum.categories),
    "tags": ("icons/tags", AppScreenEnum.tags),
    "offers": ("images/offers", AppScreenEnum.offers),
    "policies": ("images/policies", AppScreenEnum.about_us),
    "profile": ("images/profile", AppScreenEnum.settings),
}


def _check_kind_permission(current_user, kind: str) -> AppScreenEnum:
    """Raise 4xx unless the caller can write on the screen this kind belongs to."""
    entry = _KIND_MAP.get(kind)
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported upload kind {kind!r}. Allowed: {sorted(_KIND_MAP)}",
        )
    subdir, screen = entry
    roles = {role.role.value for role in current_user.roles}
    if AppRoleEnum.admin.value in roles:
        return subdir
    permission = next(
        (item for item in current_user.screen_permissions if item.screen.value == screen.value),
        None,
    )
    if not permission or not permission.can_write:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Missing {screen.value}.write permission",
        )
    return subdir


@router.post("/image")
async def upload_image(
    file: UploadFile = File(...),
    kind: str = Query(..., description="Which module the image belongs to (e.g. 'products')"),
    current_user=Depends(get_current_user),
) -> dict:
    subdir = _check_kind_permission(current_user, kind)
    rel_path, _ = await save_upload(file, subdir, IMAGE_EXTENSIONS, MAX_IMAGE_BYTES)
    return success_response(
        "Image uploaded successfully",
        {"path": rel_path, "url": get_public_url(rel_path)},
    )

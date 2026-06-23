"""Policy (CMS content page) business logic with object-storage image handling.

The four policy slugs are a fixed set. Each is one row; `images` holds object-
storage relative paths (only About Us uses the slideshow gallery today).
"""

from __future__ import annotations

import json

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import logger
from app.models.models import PolicyModel
from app.repositories import policy_repository as repo
from app.utils.storage import (
    IMAGE_EXTENSIONS,
    MAX_IMAGE_BYTES,
    delete_upload,
    get_public_url,
    save_upload,
)


POLICY_IMAGE_SUBDIR = "images/policies"

# The canonical fixed set of content pages (slug -> default title).
POLICY_TITLES = {
    "cookies-policy": "Cookies Policy",
    "about-us": "About Us",
    "order-cancellation-policy": "Order Cancellation Policy",
    "payment-and-security": "Payment and Security",
}
ALLOWED_SLUGS = set(POLICY_TITLES)


def serialize_policy(policy: PolicyModel) -> dict:
    paths = list(policy.images or [])
    return {
        "id": str(policy.id),
        "slug": policy.slug,
        "title": policy.title,
        "content": policy.content or "",
        # Each image carries the storage path (for round-trip "keep") + a public URL.
        "images": [{"path": path, "url": get_public_url(path)} for path in paths],
        "created_at": policy.created_at,
        "updated_at": policy.updated_at,
    }


def _empty_shell(slug: str) -> dict:
    return {
        "id": None,
        "slug": slug,
        "title": POLICY_TITLES[slug],
        "content": "",
        "images": [],
        "created_at": None,
        "updated_at": None,
    }


async def _ensure_policy(db: AsyncSession, slug: str) -> PolicyModel:
    """Return the row, lazily creating it for a known slug if the seed is missing."""
    policy = await repo.get_by_slug(db, slug)
    if policy:
        return policy
    if slug not in ALLOWED_SLUGS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")
    policy = await repo.create(
        db, {"slug": slug, "title": POLICY_TITLES[slug], "content": None, "images": []}
    )
    await db.commit()
    return await repo.get_by_slug(db, slug)


async def list_policies(db: AsyncSession) -> list[dict]:
    items = await repo.list_all(db)
    return [serialize_policy(p) for p in items]


async def get_policy(db: AsyncSession, slug: str) -> dict:
    """Admin read — ensures the (fixed-set) row exists."""
    policy = await _ensure_policy(db, slug)
    return serialize_policy(policy)


async def get_public_policy(db: AsyncSession, slug: str) -> dict:
    """Public read — returns a graceful empty shell for a known-but-unseeded slug."""
    policy = await repo.get_by_slug(db, slug)
    if policy:
        return serialize_policy(policy)
    if slug not in ALLOWED_SLUGS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")
    return _empty_shell(slug)


async def update_policy(
    db: AsyncSession,
    *,
    slug: str,
    content: str | None,
    title: str | None,
    keep_images: str | None,
    files: list[UploadFile] | None,
) -> dict:
    if slug not in ALLOWED_SLUGS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown policy")

    policy = await repo.get_by_slug(db, slug)
    if not policy:
        policy = await repo.create(
            db, {"slug": slug, "title": title or POLICY_TITLES[slug], "content": None, "images": []}
        )

    updates: dict = {}
    if content is not None:
        updates["content"] = content
    if title is not None and title.strip():
        updates["title"] = title.strip()

    old_paths = list(policy.images or [])
    removed_paths: list[str] = []

    # Image management only runs when keep_images is supplied (About Us editor).
    # Content-only saves (other policies) leave the images column untouched.
    if keep_images is not None:
        try:
            parsed = json.loads(keep_images) if keep_images.strip() else []
        except json.JSONDecodeError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid keep_images payload")
        # Only retain paths that actually belong to this policy.
        keep = [p for p in parsed if isinstance(p, str) and p in old_paths]

        new_paths: list[str] = []
        for upload in files or []:
            if upload and upload.filename:
                rel_path, _ = await save_upload(
                    upload, f"{POLICY_IMAGE_SUBDIR}/{slug}", IMAGE_EXTENSIONS, MAX_IMAGE_BYTES
                )
                new_paths.append(rel_path)

        updates["images"] = keep + new_paths
        removed_paths = [p for p in old_paths if p not in keep]

    if updates:
        await repo.update(db, policy, updates)
        await db.commit()

    # Delete superseded files only after the row update commits cleanly.
    for path in removed_paths:
        delete_upload(path)

    refreshed = await repo.get_by_slug(db, slug)
    logger.info("Policy updated slug=%s images=%d", slug, len(refreshed.images or []))
    return serialize_policy(refreshed)

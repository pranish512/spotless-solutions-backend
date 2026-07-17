"""Services CRUD business logic with file storage orchestration."""

from __future__ import annotations

import re
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import logger
from app.models.models import ServiceModel, UserStatusEnum
from app.repositories import services_repository as repo
from app.utils.storage import (
    IMAGE_EXTENSIONS,
    MAX_IMAGE_BYTES,
    MAX_PDF_BYTES,
    PDF_EXTENSIONS,
    delete_upload,
    get_public_url,
    save_upload,
)


SERVICE_IMAGE_SUBDIR = "images/services"
SERVICE_BROCHURE_SUBDIR = "docs/services"


_slug_re = re.compile(r"[^a-z0-9]+")


def _slugify(value: str) -> str:
    slug = _slug_re.sub("-", value.lower()).strip("-")
    return slug or uuid4().hex[:8]


async def _unique_slug(db: AsyncSession, base: str, exclude_id: UUID | None = None) -> str:
    slug = _slugify(base)
    candidate = slug
    suffix = 2
    while True:
        existing = await repo.get_by_slug(db, candidate)
        if existing is None or existing.id == exclude_id:
            return candidate
        candidate = f"{slug}-{suffix}"
        suffix += 1


def _parse_status(value: str | None, *, default: UserStatusEnum = UserStatusEnum.active) -> UserStatusEnum:
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"active", "true", "1", "yes"}:
        return UserStatusEnum.active
    if normalized in {"inactive", "false", "0", "no"}:
        return UserStatusEnum.inactive
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Invalid status value: {value!r}",
    )


def serialize_service(service: ServiceModel) -> dict:
    return {
        "id": str(service.id),
        "name": service.name,
        "slug": service.slug,
        "description": service.description,
        "image_url": get_public_url(service.image_path),
        "brochure_url": get_public_url(service.brochure_path),
        "brochure_name": service.brochure_original_name,
        "status": service.status.value,
        "sort_order": service.sort_order,
        "created_at": service.created_at,
        "updated_at": service.updated_at,
    }


async def list_services(
    db: AsyncSession,
    *,
    page: int = 1,
    limit: int = 100,
    search: str | None = None,
    active_only: bool = False,
) -> dict:
    status_filter = UserStatusEnum.active if active_only else None
    items, total = await repo.list_services(
        db, page=page, limit=limit, search=search, status_filter=status_filter
    )
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": [serialize_service(item) for item in items],
    }


async def get_service(db: AsyncSession, service_id: UUID) -> dict:
    service = await repo.get_by_id(db, service_id)
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    return serialize_service(service)


async def get_service_by_slug(db: AsyncSession, slug: str) -> dict:
    service = await repo.get_by_slug(db, slug)
    if not service or service.status != UserStatusEnum.active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    return serialize_service(service)


async def create_service(
    db: AsyncSession,
    *,
    name: str,
    description: str | None,
    status_value: str | None,
    sort_order: int,
    image: UploadFile | None,
    brochure: UploadFile | None,
) -> dict:
    name = (name or "").strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Service name is required")
    if await repo.get_by_name(db, name):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Service name already exists")

    slug = await _unique_slug(db, name)
    parsed_status = _parse_status(status_value)

    image_path = None
    brochure_path = None
    brochure_original = None
    if image is not None and image.filename:
        image_path, _ = await save_upload(
            image, SERVICE_IMAGE_SUBDIR, IMAGE_EXTENSIONS, MAX_IMAGE_BYTES
        )
    if brochure is not None and brochure.filename:
        brochure_path, brochure_original = await save_upload(
            brochure, SERVICE_BROCHURE_SUBDIR, PDF_EXTENSIONS, MAX_PDF_BYTES
        )

    service = await repo.create_service(
        db,
        {
            "name": name,
            "slug": slug,
            "description": description,
            "status": parsed_status,
            "sort_order": sort_order,
            "image_path": image_path,
            "brochure_path": brochure_path,
            "brochure_original_name": brochure_original,
        },
    )
    await db.commit()
    refreshed = await repo.get_by_id(db, service.id)
    logger.info("Service created id=%s slug=%s", refreshed.id, refreshed.slug)
    return serialize_service(refreshed)


async def update_service(
    db: AsyncSession,
    *,
    service_id: UUID,
    name: str | None,
    description: str | None,
    status_value: str | None,
    sort_order: int | None,
    image: UploadFile | None,
    brochure: UploadFile | None,
    clear_brochure: bool,
) -> dict:
    service = await repo.get_by_id(db, service_id)
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")

    updates: dict = {}
    if name is not None and name.strip() and name.strip() != service.name:
        new_name = name.strip()
        existing = await repo.get_by_name(db, new_name)
        if existing and existing.id != service.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Service name already exists")
        updates["name"] = new_name
        updates["slug"] = await _unique_slug(db, new_name, exclude_id=service.id)
    if description is not None:
        updates["description"] = description
    if status_value is not None:
        updates["status"] = _parse_status(status_value, default=service.status)
    if sort_order is not None:
        updates["sort_order"] = sort_order

    old_image = service.image_path
    old_brochure = service.brochure_path
    new_image_path: str | None = None
    new_brochure_path: str | None = None
    new_brochure_original: str | None = None

    if image is not None and image.filename:
        new_image_path, _ = await save_upload(
            image, SERVICE_IMAGE_SUBDIR, IMAGE_EXTENSIONS, MAX_IMAGE_BYTES
        )
        updates["image_path"] = new_image_path
    if brochure is not None and brochure.filename:
        new_brochure_path, new_brochure_original = await save_upload(
            brochure, SERVICE_BROCHURE_SUBDIR, PDF_EXTENSIONS, MAX_PDF_BYTES
        )
        updates["brochure_path"] = new_brochure_path
        updates["brochure_original_name"] = new_brochure_original
    elif clear_brochure:
        updates["brochure_path"] = None
        updates["brochure_original_name"] = None

    if updates:
        await repo.update_service(db, service, updates)
        await db.commit()

    # Delete superseded files only after the row update commits cleanly so a
    # transactional failure can't strand the DB pointing at a missing file.
    # delete_upload() is a no-op for data: URLs, so switching image storage
    # to data URLs still cleans up any previously-stored filesystem image.
    if new_image_path and old_image and old_image != new_image_path:
        delete_upload(old_image)
    if (new_brochure_path or clear_brochure) and old_brochure:
        delete_upload(old_brochure)

    refreshed = await repo.get_by_id(db, service.id)
    return serialize_service(refreshed)


async def toggle_status(db: AsyncSession, service_id: UUID, active: bool) -> dict:
    service = await repo.get_by_id(db, service_id)
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    target = UserStatusEnum.active if active else UserStatusEnum.inactive
    if service.status != target:
        await repo.update_service(db, service, {"status": target})
        await db.commit()
    refreshed = await repo.get_by_id(db, service.id)
    return serialize_service(refreshed)


async def delete_service(db: AsyncSession, service_id: UUID) -> None:
    service = await repo.get_by_id(db, service_id)
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    image_path = service.image_path
    brochure_path = service.brochure_path
    await repo.delete_service(db, service_id)
    await db.commit()
    delete_upload(image_path)
    delete_upload(brochure_path)

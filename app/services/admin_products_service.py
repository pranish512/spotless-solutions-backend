from urllib.parse import urlparse
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import ProductTypeEnum
from app.repositories import admin_products_repository as repo
from app.schemas.admin_products import ProductCreate, ProductRead, ProductUpdate
from app.utils.storage import ATTACHMENT_URL_PREFIX, get_public_url


_ATTACHMENT_PREFIX = f"/{ATTACHMENT_URL_PREFIX}/"


def _normalize_asset_ref(value: str | None) -> str | None:
    """Collapse any inbound image reference to the canonical DB form.

    Ensures the ``product.image`` / ``variant.image`` / ``product_image.url``
    columns only ever hold ``/attachment/...`` paths (never a scheme+host and
    never a base64 data URL from a re-uploaded form). Callers that already
    submit a path get it echoed back unchanged.

    Kept permissive so a manual override with an external URL still works —
    only our own /attachment origin gets stripped.
    """
    if value is None:
        return None
    v = value.strip()
    if not v:
        return None
    if v.startswith("data:"):
        # Legacy inline data URLs — pass through so re-saving an old row
        # without touching the image doesn't destroy the reference. Any real
        # new upload goes through /admin/uploads/image and never hits this.
        return v
    if v.startswith(("http://", "https://")):
        parsed = urlparse(v)
        path = parsed.path or ""
        if path.startswith(_ATTACHMENT_PREFIX):
            return path
        return v
    if not v.startswith("/"):
        v = "/" + v
    return v


def _product_fields(payload: ProductCreate | ProductUpdate) -> dict:
    data = payload.model_dump(
        exclude={"tag_ids", "variants", "images", "bundle_items"},
        exclude_unset=True,
    )
    if "image" in data:
        data["image"] = _normalize_asset_ref(data.get("image"))
    if "video_demo" in data:
        data["video_demo"] = _normalize_asset_ref(data.get("video_demo"))
    return data


def _normalize_variants(variants: list) -> list[dict]:
    rows = [item.model_dump() for item in variants]
    for row in rows:
        row["image"] = _normalize_asset_ref(row.get("image"))
    return rows


def _normalize_images(images: list) -> list[dict]:
    rows = [item.model_dump() for item in images]
    for row in rows:
        row["url"] = _normalize_asset_ref(row.get("url"))
    return rows


def _serialize_product(product) -> dict:
    data = ProductRead.model_validate(product).model_dump(mode="json")
    # Wrap stored paths in scheme://host so the client can just <img src=> them.
    data["image"] = get_public_url(product.image)
    data["video_demo"] = get_public_url(product.video_demo)
    data["tag_ids"] = [str(row.tag_id) for row in product.product_tags]
    data["variants"] = [
        {
            "id": str(row.id),
            "sku": row.sku,
            "size": row.size,
            "volume": row.volume,
            "color": row.color,
            "selling_price": row.selling_price,
            "quantity_available": row.quantity_available,
            "image": get_public_url(row.image),
            "active": row.active,
        }
        for row in product.variants
    ]
    data["images"] = [
        {"id": str(row.id), "url": get_public_url(row.url), "alt": row.alt, "sort_order": row.sort_order}
        for row in product.images
    ]
    data["bundle_items"] = [
        {
            "id": str(row.id),
            "child_product_id": str(row.child_product_id),
            "quantity": row.quantity,
        }
        for row in product.bundle_items
    ]
    return data


async def create_product(db: AsyncSession, payload: ProductCreate) -> dict:
    product = await repo.create_product(db, _product_fields(payload))
    await repo.replace_product_tags(db, product.id, payload.tag_ids)
    await repo.replace_variants(db, product.id, _normalize_variants(payload.variants))
    await repo.replace_images(db, product.id, _normalize_images(payload.images))
    await repo.replace_bundle_items(db, product.id, [item.model_dump() for item in payload.bundle_items])
    await db.commit()
    created = await repo.get_product(db, product.id)
    return _serialize_product(created)


def _serialize_list_row(product) -> dict:
    data = ProductRead.model_validate(product).model_dump(mode="json")
    data["image"] = get_public_url(product.image)
    data["video_demo"] = get_public_url(product.video_demo)
    return data


async def list_products(
    db: AsyncSession,
    page: int,
    limit: int,
    search: str | None,
    active: bool | None,
    category_id: UUID | None,
    product_type: ProductTypeEnum | None,
    tag_id: UUID | None,
) -> tuple[int, list[dict]]:
    total, products = await repo.list_products(db, page, limit, search, active, category_id, product_type, tag_id)
    return total, [_serialize_list_row(product) for product in products]


async def get_product(db: AsyncSession, product_id: UUID) -> dict:
    product = await repo.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return _serialize_product(product)


async def update_product(db: AsyncSession, product_id: UUID, payload: ProductUpdate) -> dict:
    product = await repo.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    for key, value in _product_fields(payload).items():
        setattr(product, key, value)
    if payload.tag_ids is not None:
        await repo.replace_product_tags(db, product_id, payload.tag_ids)
    if payload.variants is not None:
        await repo.replace_variants(db, product_id, _normalize_variants(payload.variants))
    if payload.images is not None:
        await repo.replace_images(db, product_id, _normalize_images(payload.images))
    if payload.bundle_items is not None:
        await repo.replace_bundle_items(db, product_id, [item.model_dump() for item in payload.bundle_items])
    await db.commit()
    updated = await repo.get_product(db, product_id)
    return _serialize_product(updated)


async def delete_product(db: AsyncSession, product_id: UUID) -> None:
    product = await repo.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    await repo.delete_product(db, product)
    await db.commit()


async def toggle_product(db: AsyncSession, product_id: UUID, active: bool) -> dict:
    return await update_product(db, product_id, ProductUpdate(active=active))

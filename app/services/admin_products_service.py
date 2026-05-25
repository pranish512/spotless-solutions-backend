from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import ProductTypeEnum
from app.repositories import admin_products_repository as repo
from app.schemas.admin_products import ProductCreate, ProductRead, ProductUpdate


def _product_fields(payload: ProductCreate | ProductUpdate) -> dict:
    return payload.model_dump(
        exclude={"tag_ids", "variants", "images", "bundle_items"},
        exclude_unset=True,
    )


def _serialize_product(product) -> dict:
    data = ProductRead.model_validate(product).model_dump(mode="json")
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
            "image": row.image,
            "active": row.active,
        }
        for row in product.variants
    ]
    data["images"] = [
        {"id": str(row.id), "url": row.url, "alt": row.alt, "sort_order": row.sort_order}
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
    await repo.replace_variants(db, product.id, [item.model_dump() for item in payload.variants])
    await repo.replace_images(db, product.id, [item.model_dump() for item in payload.images])
    await repo.replace_bundle_items(db, product.id, [item.model_dump() for item in payload.bundle_items])
    await db.commit()
    created = await repo.get_product(db, product.id)
    return _serialize_product(created)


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
    return total, [ProductRead.model_validate(product).model_dump(mode="json") for product in products]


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
        await repo.replace_variants(db, product_id, [item.model_dump() for item in payload.variants])
    if payload.images is not None:
        await repo.replace_images(db, product_id, [item.model_dump() for item in payload.images])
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

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import ProductModel, WishlistModel
from app.repositories import wishlist_repository as repo


def serialize_wishlist_item(entry: WishlistModel) -> dict:
    product = entry.product
    return {
        "id": str(entry.id),
        "product_id": str(entry.product_id),
        "product_name": product.name if product else "",
        "product_slug": product.slug if product else None,
        "product_image": (product.image if product else None) or None,
        "product_price": int(product.selling_price) if product else None,
        "product_actual_price": int(product.actual_price) if product else None,
        "product_active": bool(product.active) if product else False,
        "created_at": entry.created_at,
    }


async def list_wishlist(
    db: AsyncSession, user_id: UUID, *, page: int, limit: int
) -> dict:
    items, total = await repo.list_for_user(db, user_id, page=page, limit=limit)
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": [serialize_wishlist_item(item) for item in items],
    }


async def add_to_wishlist(db: AsyncSession, user_id: UUID, product_id: UUID) -> dict:
    product = (
        await db.execute(select(ProductModel).where(ProductModel.id == product_id))
    ).scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    existing = await repo.get_by_user_and_product(db, user_id, product_id)
    if existing:
        return serialize_wishlist_item(existing)
    entry = await repo.create(db, user_id, product_id)
    await db.commit()
    refreshed = await repo.get_by_user_and_product(db, user_id, product_id)
    return serialize_wishlist_item(refreshed or entry)


async def remove_from_wishlist(
    db: AsyncSession, user_id: UUID, product_id: UUID
) -> None:
    removed = await repo.delete_by_user_and_product(db, user_id, product_id)
    if removed == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wishlist entry not found")
    await db.commit()


async def clear_wishlist(db: AsyncSession, user_id: UUID) -> int:
    count = await repo.clear_for_user(db, user_id)
    await db.commit()
    return count

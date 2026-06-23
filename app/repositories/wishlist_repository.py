from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import WishlistModel


async def list_for_user(
    db: AsyncSession,
    user_id: UUID,
    *,
    page: int = 1,
    limit: int = 50,
) -> tuple[list[WishlistModel], int]:
    base = (
        select(WishlistModel)
        .options(selectinload(WishlistModel.product))
        .where(WishlistModel.user_id == user_id)
    )
    count_query = select(func.count(WishlistModel.id)).where(WishlistModel.user_id == user_id)

    offset = max(page - 1, 0) * limit
    items = (
        await db.execute(
            base.order_by(WishlistModel.created_at.desc()).offset(offset).limit(limit)
        )
    ).scalars().all()
    total = (await db.execute(count_query)).scalar() or 0
    return list(items), int(total)


async def get_by_user_and_product(
    db: AsyncSession, user_id: UUID, product_id: UUID
) -> WishlistModel | None:
    result = await db.execute(
        select(WishlistModel)
        .options(selectinload(WishlistModel.product))
        .where(
            WishlistModel.user_id == user_id,
            WishlistModel.product_id == product_id,
        )
    )
    return result.scalar_one_or_none()


async def create(db: AsyncSession, user_id: UUID, product_id: UUID) -> WishlistModel:
    entry = WishlistModel(user_id=user_id, product_id=product_id)
    db.add(entry)
    await db.flush()
    return entry


async def delete_by_user_and_product(
    db: AsyncSession, user_id: UUID, product_id: UUID
) -> int:
    result = await db.execute(
        delete(WishlistModel).where(
            WishlistModel.user_id == user_id,
            WishlistModel.product_id == product_id,
        )
    )
    return result.rowcount or 0


async def clear_for_user(db: AsyncSession, user_id: UUID) -> int:
    result = await db.execute(delete(WishlistModel).where(WishlistModel.user_id == user_id))
    return result.rowcount or 0

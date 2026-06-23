from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import ReachUsModel


async def get_singleton(db: AsyncSession) -> ReachUsModel | None:
    result = await db.execute(select(ReachUsModel).order_by(ReachUsModel.created_at.asc()).limit(1))
    return result.scalar_one_or_none()


async def create(db: AsyncSession, data: dict) -> ReachUsModel:
    item = ReachUsModel(**data)
    db.add(item)
    await db.flush()
    return item


async def update(db: AsyncSession, item: ReachUsModel, data: dict) -> ReachUsModel:
    for key, value in data.items():
        setattr(item, key, value)
    await db.flush()
    return item

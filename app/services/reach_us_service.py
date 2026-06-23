"""Reach Us — single contact record (read + in-place edit, no delete)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import ReachUsModel
from app.repositories import reach_us_repository as repo
from app.schemas.reach_us import ReachUsUpdate


def serialize_reach_us(item: ReachUsModel) -> dict:
    return {
        "id": str(item.id),
        "email": item.email or "",
        "phone": item.phone or "",
        "availability": item.availability or "",
        "location": item.location or "",
        "updated_at": item.updated_at,
    }


async def _ensure(db: AsyncSession) -> ReachUsModel:
    item = await repo.get_singleton(db)
    if item is None:
        item = await repo.create(db, {})
        await db.commit()
        item = await repo.get_singleton(db)
    return item


async def get_reach_us(db: AsyncSession) -> dict:
    return serialize_reach_us(await _ensure(db))


async def update_reach_us(db: AsyncSession, payload: ReachUsUpdate) -> dict:
    item = await _ensure(db)
    values = payload.model_dump(exclude_unset=True)
    if values:
        await repo.update(db, item, values)
        await db.commit()
    refreshed = await repo.get_singleton(db)
    return serialize_reach_us(refreshed)

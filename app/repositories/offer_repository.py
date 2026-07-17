from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import OfferModel


async def list_all(db: AsyncSession) -> list[OfferModel]:
    result = await db.execute(
        select(OfferModel).order_by(OfferModel.sort_order.asc(), OfferModel.created_at.asc())
    )
    return list(result.scalars().all())


async def list_enabled(db: AsyncSession) -> list[OfferModel]:
    result = await db.execute(
        select(OfferModel)
        .where(OfferModel.enabled.is_(True))
        .order_by(OfferModel.sort_order.asc(), OfferModel.created_at.asc())
    )
    return list(result.scalars().all())


async def get_by_id(db: AsyncSession, offer_id: UUID) -> OfferModel | None:
    result = await db.execute(select(OfferModel).where(OfferModel.id == offer_id))
    return result.scalar_one_or_none()


async def create(db: AsyncSession, data: dict) -> OfferModel:
    offer = OfferModel(**data)
    db.add(offer)
    await db.flush()
    return offer


async def update_fields(db: AsyncSession, offer: OfferModel, data: dict) -> OfferModel:
    for key, value in data.items():
        setattr(offer, key, value)
    await db.flush()
    return offer


async def delete_by_id(db: AsyncSession, offer_id: UUID) -> None:
    await db.execute(delete(OfferModel).where(OfferModel.id == offer_id))

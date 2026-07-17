from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import OfferModel
from app.repositories import offer_repository as repo


def serialize_offer(offer: OfferModel) -> dict:
    return {
        "id": str(offer.id),
        "title": offer.title,
        "description": offer.description,
        "enabled": bool(offer.enabled),
        "sort_order": int(offer.sort_order),
        "created_at": offer.created_at,
        "updated_at": offer.updated_at,
    }


async def list_offers(db: AsyncSession, *, enabled_only: bool = False) -> list[dict]:
    items = await (
        repo.list_enabled(db) if enabled_only else repo.list_all(db)
    )
    return [serialize_offer(o) for o in items]


async def create_offer(db: AsyncSession, data: dict) -> dict:
    offer = await repo.create(db, data)
    await db.commit()
    return serialize_offer(offer)


async def update_offer(db: AsyncSession, offer_id: UUID, data: dict) -> dict:
    offer = await repo.get_by_id(db, offer_id)
    if not offer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found")
    if data:
        await repo.update_fields(db, offer, data)
        await db.commit()
        await db.refresh(offer)
    return serialize_offer(offer)


async def toggle_offer(db: AsyncSession, offer_id: UUID) -> dict:
    offer = await repo.get_by_id(db, offer_id)
    if not offer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found")
    await repo.update_fields(db, offer, {"enabled": not offer.enabled})
    await db.commit()
    return serialize_offer(offer)


async def delete_offer(db: AsyncSession, offer_id: UUID) -> None:
    offer = await repo.get_by_id(db, offer_id)
    if not offer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found")
    await repo.delete_by_id(db, offer_id)
    await db.commit()

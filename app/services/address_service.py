from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import AddressModel
from app.repositories import address_repository as repo


def serialize_address(address: AddressModel) -> dict:
    return {
        "id": str(address.id),
        "label": address.label,
        "full_name": address.full_name,
        "line1": address.line1,
        "line2": address.line2,
        "city": address.city,
        "state": address.state,
        "pincode": address.pincode,
        "country": address.country,
        "phone": address.phone,
        "is_default": address.is_default,
        "created_at": address.created_at,
        "updated_at": address.updated_at,
    }


async def list_addresses(
    db: AsyncSession, user_id: UUID, *, page: int, limit: int
) -> dict:
    items, total = await repo.list_for_user(db, user_id, page=page, limit=limit)
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": [serialize_address(a) for a in items],
    }


async def get_address(db: AsyncSession, user_id: UUID, address_id: UUID) -> dict:
    address = await repo.get_by_id_for_user(db, user_id, address_id)
    if not address:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found")
    return serialize_address(address)


async def create_address(db: AsyncSession, user_id: UUID, data: dict) -> dict:
    payload = {**data, "user_id": user_id}
    if payload.get("is_default"):
        await repo.clear_default_for_user(db, user_id)
    address = await repo.create(db, payload)
    await db.commit()
    return serialize_address(address)


async def update_address(
    db: AsyncSession, user_id: UUID, address_id: UUID, data: dict
) -> dict:
    address = await repo.get_by_id_for_user(db, user_id, address_id)
    if not address:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found")
    if data.get("is_default") is True and not address.is_default:
        await repo.clear_default_for_user(db, user_id)
    await repo.update_fields(db, address, data)
    await db.commit()
    return serialize_address(address)


async def set_default_address(db: AsyncSession, user_id: UUID, address_id: UUID) -> dict:
    address = await repo.get_by_id_for_user(db, user_id, address_id)
    if not address:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found")
    if not address.is_default:
        await repo.clear_default_for_user(db, user_id)
        await repo.update_fields(db, address, {"is_default": True})
    await db.commit()
    return serialize_address(address)


async def delete_address(db: AsyncSession, user_id: UUID, address_id: UUID) -> None:
    address = await repo.get_by_id_for_user(db, user_id, address_id)
    if not address:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found")
    await repo.delete_by_id(db, address_id)
    await db.commit()

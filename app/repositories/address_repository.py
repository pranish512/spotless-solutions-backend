from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import AddressModel


async def list_for_user(
    db: AsyncSession,
    user_id: UUID,
    *,
    page: int = 1,
    limit: int = 50,
) -> tuple[list[AddressModel], int]:
    base = select(AddressModel).where(AddressModel.user_id == user_id)
    count_query = select(func.count(AddressModel.id)).where(AddressModel.user_id == user_id)

    offset = max(page - 1, 0) * limit
    items = (
        await db.execute(
            base.order_by(AddressModel.is_default.desc(), AddressModel.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
    ).scalars().all()
    total = (await db.execute(count_query)).scalar() or 0
    return list(items), int(total)


async def get_by_id_for_user(
    db: AsyncSession, user_id: UUID, address_id: UUID
) -> AddressModel | None:
    result = await db.execute(
        select(AddressModel).where(
            AddressModel.id == address_id,
            AddressModel.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def create(db: AsyncSession, data: dict) -> AddressModel:
    address = AddressModel(**data)
    db.add(address)
    await db.flush()
    return address


async def update_fields(db: AsyncSession, address: AddressModel, data: dict) -> AddressModel:
    for key, value in data.items():
        setattr(address, key, value)
    await db.flush()
    return address


async def delete_by_id(db: AsyncSession, address_id: UUID) -> None:
    await db.execute(delete(AddressModel).where(AddressModel.id == address_id))


async def clear_default_for_user(db: AsyncSession, user_id: UUID) -> None:
    await db.execute(
        update(AddressModel)
        .where(AddressModel.user_id == user_id, AddressModel.is_default.is_(True))
        .values(is_default=False)
    )

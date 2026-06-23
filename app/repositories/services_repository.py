from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import ServiceModel, UserStatusEnum


async def list_services(
    db: AsyncSession,
    *,
    page: int = 1,
    limit: int = 100,
    search: str | None = None,
    status_filter: UserStatusEnum | None = None,
) -> tuple[list[ServiceModel], int]:
    base_query = select(ServiceModel)
    count_query = select(func.count(ServiceModel.id))

    if search:
        like = f"%{search.lower()}%"
        base_query = base_query.where(func.lower(ServiceModel.name).like(like))
        count_query = count_query.where(func.lower(ServiceModel.name).like(like))
    if status_filter is not None:
        base_query = base_query.where(ServiceModel.status == status_filter)
        count_query = count_query.where(ServiceModel.status == status_filter)

    offset = max(page - 1, 0) * limit
    items_result = await db.execute(
        base_query.order_by(ServiceModel.sort_order.asc(), ServiceModel.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    total = (await db.execute(count_query)).scalar() or 0
    return list(items_result.scalars().all()), int(total)


async def get_by_id(db: AsyncSession, service_id: UUID) -> ServiceModel | None:
    result = await db.execute(select(ServiceModel).where(ServiceModel.id == service_id))
    return result.scalar_one_or_none()


async def get_by_slug(db: AsyncSession, slug: str) -> ServiceModel | None:
    result = await db.execute(select(ServiceModel).where(ServiceModel.slug == slug))
    return result.scalar_one_or_none()


async def get_by_name(db: AsyncSession, name: str) -> ServiceModel | None:
    result = await db.execute(
        select(ServiceModel).where(func.lower(ServiceModel.name) == name.lower())
    )
    return result.scalar_one_or_none()


async def create_service(db: AsyncSession, data: dict) -> ServiceModel:
    service = ServiceModel(**data)
    db.add(service)
    await db.flush()
    return service


async def update_service(db: AsyncSession, service: ServiceModel, data: dict) -> ServiceModel:
    for key, value in data.items():
        setattr(service, key, value)
    await db.flush()
    return service


async def delete_service(db: AsyncSession, service_id: UUID) -> None:
    await db.execute(delete(ServiceModel).where(ServiceModel.id == service_id))

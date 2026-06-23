from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import PaymentModel


async def get_by_id(db: AsyncSession, payment_id: UUID) -> PaymentModel | None:
    result = await db.execute(select(PaymentModel).where(PaymentModel.id == payment_id))
    return result.scalar_one_or_none()


async def list_for_order(db: AsyncSession, order_id: UUID) -> list[PaymentModel]:
    result = await db.execute(
        select(PaymentModel)
        .where(PaymentModel.order_id == order_id)
        .order_by(PaymentModel.created_at.desc())
    )
    return list(result.scalars().all())


async def list_all(
    db: AsyncSession,
    *,
    page: int,
    limit: int,
    status_filter: str | None = None,
) -> tuple[list[PaymentModel], int]:
    base = select(PaymentModel)
    count_query = select(func.count(PaymentModel.id))
    if status_filter:
        base = base.where(PaymentModel.status == status_filter)
        count_query = count_query.where(PaymentModel.status == status_filter)
    offset = max(page - 1, 0) * limit
    items = (
        await db.execute(
            base.order_by(PaymentModel.created_at.desc()).offset(offset).limit(limit)
        )
    ).scalars().all()
    total = (await db.execute(count_query)).scalar() or 0
    return list(items), int(total)


async def create(db: AsyncSession, data: dict) -> PaymentModel:
    payment = PaymentModel(**data)
    db.add(payment)
    await db.flush()
    return payment


async def update_fields(db: AsyncSession, payment: PaymentModel, data: dict) -> PaymentModel:
    for key, value in data.items():
        setattr(payment, key, value)
    await db.flush()
    return payment

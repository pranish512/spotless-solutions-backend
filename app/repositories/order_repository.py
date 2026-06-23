from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import (
    OrderItemModel,
    OrderModel,
    OrderStatusEnum,
    OrderStatusHistoryModel,
    PaymentModel,
)


def _order_query_with_relations():
    return select(OrderModel).options(
        selectinload(OrderModel.items),
        selectinload(OrderModel.status_history),
        selectinload(OrderModel.payments),
        selectinload(OrderModel.shipping_address),
        selectinload(OrderModel.billing_address),
        selectinload(OrderModel.profile),
    )


async def get_by_id(db: AsyncSession, order_id: UUID) -> OrderModel | None:
    result = await db.execute(_order_query_with_relations().where(OrderModel.id == order_id))
    return result.scalar_one_or_none()


async def get_by_id_for_user(
    db: AsyncSession, user_id: UUID, order_id: UUID
) -> OrderModel | None:
    result = await db.execute(
        _order_query_with_relations().where(
            OrderModel.id == order_id,
            OrderModel.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def list_for_user(
    db: AsyncSession,
    user_id: UUID,
    *,
    page: int,
    limit: int,
    status_filter: str | None = None,
) -> tuple[list[OrderModel], int]:
    base = _order_query_with_relations().where(OrderModel.user_id == user_id)
    count_query = select(func.count(OrderModel.id)).where(OrderModel.user_id == user_id)
    if status_filter:
        base = base.where(OrderModel.status == status_filter)
        count_query = count_query.where(OrderModel.status == status_filter)

    offset = max(page - 1, 0) * limit
    items = (
        await db.execute(
            base.order_by(OrderModel.placed_at.desc()).offset(offset).limit(limit)
        )
    ).scalars().all()
    total = (await db.execute(count_query)).scalar() or 0
    return list(items), int(total)


async def list_all(
    db: AsyncSession,
    *,
    page: int,
    limit: int,
    status_filter: str | None = None,
    search: str | None = None,
) -> tuple[list[OrderModel], int]:
    base = _order_query_with_relations()
    count_query = select(func.count(OrderModel.id))
    if status_filter:
        base = base.where(OrderModel.status == status_filter)
        count_query = count_query.where(OrderModel.status == status_filter)
    if search:
        like = f"%{search.lower()}%"
        base = base.where(func.lower(OrderModel.order_number).like(like))
        count_query = count_query.where(func.lower(OrderModel.order_number).like(like))

    offset = max(page - 1, 0) * limit
    items = (
        await db.execute(
            base.order_by(OrderModel.placed_at.desc()).offset(offset).limit(limit)
        )
    ).scalars().all()
    total = (await db.execute(count_query)).scalar() or 0
    return list(items), int(total)


async def add_status_history(
    db: AsyncSession,
    *,
    order_id: UUID,
    from_status: OrderStatusEnum | None,
    to_status: OrderStatusEnum,
    changed_by: UUID | None,
    note: str | None,
) -> OrderStatusHistoryModel:
    entry = OrderStatusHistoryModel(
        order_id=order_id,
        from_status=from_status,
        to_status=to_status,
        changed_by=changed_by,
        note=note,
    )
    db.add(entry)
    await db.flush()
    return entry


async def delete_by_id(db: AsyncSession, order_id: UUID) -> None:
    await db.execute(delete(OrderModel).where(OrderModel.id == order_id))


async def add_payment(
    db: AsyncSession,
    *,
    order_id: UUID,
    provider: str,
    amount: int,
) -> PaymentModel:
    from app.models.models import PaymentStatusEnum
    payment = PaymentModel(
        order_id=order_id,
        provider=provider,
        amount=amount,
        status=PaymentStatusEnum.initiated,
    )
    db.add(payment)
    await db.flush()
    return payment

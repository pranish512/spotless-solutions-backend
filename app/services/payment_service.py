from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status as http_status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import PaymentModel, PaymentStatusEnum
from app.repositories import order_repository as order_repo
from app.repositories import payment_repository as repo


PAYMENT_METHODS = {"upi", "card", "cod"}

# Public-facing status aliases mapped to the canonical enum values.
STATUS_ALIASES = {
    "pending": PaymentStatusEnum.initiated,
    "initiated": PaymentStatusEnum.initiated,
    "success": PaymentStatusEnum.succeeded,
    "succeeded": PaymentStatusEnum.succeeded,
    "failed": PaymentStatusEnum.failed,
    "refunded": PaymentStatusEnum.refunded,
}


def _parse_status(value: str) -> PaymentStatusEnum:
    normalized = (value or "").strip().lower()
    if normalized not in STATUS_ALIASES:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid payment status: {value!r}. Allowed: {sorted(STATUS_ALIASES.keys())}",
        )
    return STATUS_ALIASES[normalized]


def serialize_payment(payment: PaymentModel) -> dict:
    return {
        "id": str(payment.id),
        "order_id": str(payment.order_id),
        "provider": payment.provider,
        "provider_payment_id": payment.provider_payment_id,
        "amount": int(payment.amount),
        "currency": payment.currency,
        "status": payment.status.value,
        "paid_at": payment.paid_at,
        "created_at": payment.created_at,
    }


async def create_payment(
    db: AsyncSession,
    *,
    order_id: UUID,
    method: str,
    amount: int | None,
    provider_payment_id: str | None,
) -> dict:
    if method not in PAYMENT_METHODS:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid payment method. Allowed: {', '.join(sorted(PAYMENT_METHODS))}",
        )

    order = await order_repo.get_by_id(db, order_id)
    if not order:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Order not found")

    payment = await repo.create(
        db,
        {
            "order_id": order.id,
            "provider": method,
            "amount": amount if amount is not None else int(order.grand_total),
            "provider_payment_id": provider_payment_id,
            "status": PaymentStatusEnum.initiated,
        },
    )
    await db.commit()
    return serialize_payment(payment)


async def get_payment(db: AsyncSession, payment_id: UUID) -> dict:
    payment = await repo.get_by_id(db, payment_id)
    if not payment:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Payment not found")
    return serialize_payment(payment)


async def update_payment_status(
    db: AsyncSession,
    *,
    payment_id: UUID,
    status_input: str,
    provider_payment_id: str | None,
    raw_response: dict | None,
) -> dict:
    payment = await repo.get_by_id(db, payment_id)
    if not payment:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Payment not found")

    new_status = _parse_status(status_input)
    updates: dict = {"status": new_status}
    if provider_payment_id is not None:
        updates["provider_payment_id"] = provider_payment_id
    if raw_response is not None:
        updates["raw_response"] = raw_response
    if new_status == PaymentStatusEnum.succeeded and payment.paid_at is None:
        updates["paid_at"] = datetime.now(timezone.utc)

    await repo.update_fields(db, payment, updates)
    await db.commit()
    return serialize_payment(payment)


async def list_payments_for_order(db: AsyncSession, order_id: UUID) -> list[dict]:
    items = await repo.list_for_order(db, order_id)
    return [serialize_payment(p) for p in items]


async def list_all_payments(
    db: AsyncSession, *, page: int, limit: int, status_filter: str | None
) -> dict:
    items, total = await repo.list_all(
        db, page=page, limit=limit, status_filter=status_filter
    )
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": [serialize_payment(p) for p in items],
    }

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.db.database import get_db
from app.models.models import AppScreenEnum
from app.schemas.payment import PaymentCreate, PaymentStatusUpdate
from app.services import payment_service
from app.utils.responses import list_response, success_response


router = APIRouter(prefix="/admin/payments", tags=["admin payments"])


@router.get(
    "",
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "read"))],
)
async def list_payments(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await payment_service.list_all_payments(
        db, page=page, limit=limit, status_filter=status_filter
    )
    return list_response(
        "Payments fetched successfully",
        result["total"],
        result["page"],
        result["limit"],
        result["items"],
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "write"))],
)
async def create_payment(
    payload: PaymentCreate,
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        order_id = UUID(payload.order_id)
    except ValueError:
        from fastapi import HTTPException
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid order id")
    data = await payment_service.create_payment(
        db,
        order_id=order_id,
        method=payload.method,
        amount=payload.amount,
        provider_payment_id=payload.provider_payment_id,
    )
    return success_response("Payment created successfully", data)


@router.get(
    "/{payment_id}",
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "read"))],
)
async def get_payment(
    payment_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    data = await payment_service.get_payment(db, payment_id)
    return success_response("Payment fetched successfully", data)


@router.patch(
    "/{payment_id}/status",
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "write"))],
)
async def update_payment_status(
    payment_id: UUID,
    payload: PaymentStatusUpdate,
    db: AsyncSession = Depends(get_db),
) -> dict:
    data = await payment_service.update_payment_status(
        db,
        payment_id=payment_id,
        status_input=payload.status,
        provider_payment_id=payload.provider_payment_id,
        raw_response=payload.raw_response,
    )
    return success_response("Payment status updated", data)

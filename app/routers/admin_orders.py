from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_permission
from app.db.database import get_db
from app.models.models import AppScreenEnum, OrderStatusEnum
from app.schemas.order import OrderCancelRequest, OrderStatusUpdate
from app.services import order_service
from app.utils.responses import list_response, success_response


router = APIRouter(prefix="/admin/orders", tags=["admin orders"])


@router.get(
    "",
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "read"))],
)
async def list_all_orders(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await order_service.list_all_orders(
        db, page=page, limit=limit, status_filter=status_filter, search=search
    )
    return list_response(
        "Orders fetched successfully",
        result["total"],
        result["page"],
        result["limit"],
        result["items"],
    )


@router.get(
    "/{order_id}",
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "read"))],
)
async def get_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    data = await order_service.get_order_admin(db, order_id)
    return success_response("Order fetched successfully", data)


@router.patch(
    "/{order_id}/status",
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "write"))],
)
async def update_order_status(
    order_id: UUID,
    payload: OrderStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await order_service.update_status(
        db,
        order_id=order_id,
        new_status=payload.status,
        note=payload.note,
        actor_id=current_user.id,
    )
    return success_response("Order status updated", data)


@router.post(
    "/{order_id}/accept",
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "write"))],
)
async def accept_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await order_service.update_status(
        db,
        order_id=order_id,
        new_status=OrderStatusEnum.accepted.value,
        note="Accepted by admin",
        actor_id=current_user.id,
    )
    return success_response("Order accepted", data)


@router.post(
    "/{order_id}/reject",
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "write"))],
)
async def reject_order(
    order_id: UUID,
    payload: OrderCancelRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await order_service.update_status(
        db,
        order_id=order_id,
        new_status=OrderStatusEnum.rejected.value,
        note=f"Rejected by admin: {payload.reason}",
        actor_id=current_user.id,
    )
    return success_response("Order rejected", data)


@router.post(
    "/{order_id}/cancel",
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "write"))],
)
async def admin_cancel_order(
    order_id: UUID,
    payload: OrderCancelRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await order_service.update_status(
        db,
        order_id=order_id,
        new_status=OrderStatusEnum.cancelled.value,
        note=f"Cancelled by admin: {payload.reason}",
        actor_id=current_user.id,
    )
    return success_response("Order cancelled", data)


@router.delete(
    "/{order_id}",
    dependencies=[Depends(require_permission(AppScreenEnum.orders, "delete"))],
)
async def delete_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    await order_service.delete_order(db, order_id)
    return success_response("Order deleted successfully")

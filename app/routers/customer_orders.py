from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.database import get_db
from app.schemas.order import OrderCancelRequest, OrderPlace
from app.services import order_service
from app.utils.responses import list_response, success_response


router = APIRouter(prefix="/user/orders", tags=["customer orders"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def place_order(
    payload: OrderPlace,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await order_service.place_order(
        db,
        user_id=current_user.id,
        shipping_address_id=UUID(payload.shipping_address_id),
        billing_address_id=UUID(payload.billing_address_id) if payload.billing_address_id else None,
        payment_method=payload.payment_method,
        notes=payload.notes,
    )
    return success_response("Order placed successfully", data)


@router.get("")
async def list_my_orders(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    status_filter: str | None = Query(default=None, alias="status"),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    result = await order_service.list_my_orders(
        db, current_user.id, page=page, limit=limit, status_filter=status_filter
    )
    return list_response(
        "Orders fetched successfully",
        result["total"],
        result["page"],
        result["limit"],
        result["items"],
    )


@router.get("/{order_id}")
async def get_my_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await order_service.get_my_order(db, current_user.id, order_id)
    return success_response("Order fetched successfully", data)


@router.post("/{order_id}/cancel")
async def cancel_my_order(
    order_id: UUID,
    payload: OrderCancelRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await order_service.customer_cancel(
        db, user_id=current_user.id, order_id=order_id, reason=payload.reason
    )
    return success_response("Order cancelled successfully", data)


@router.get("/{order_id}/invoice", response_class=HTMLResponse)
async def download_invoice(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> HTMLResponse:
    order_data = await order_service.get_my_order(db, current_user.id, order_id)
    html = order_service.generate_invoice_html(order_data)
    return HTMLResponse(
        content=html,
        headers={
            "Content-Disposition": f"inline; filename=invoice-{order_data['order_number']}.html",
        },
    )

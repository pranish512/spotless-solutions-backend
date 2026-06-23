"""Order business logic — placement, lifecycle state machine, invoice generation."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException, status as http_status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import logger
from app.models.models import (
    AddressModel,
    CartStatusEnum,
    OrderModel,
    OrderItemModel,
    OrderStatusEnum,
    PaymentStatusEnum,
    ProductModel,
    ProductVariantModel,
)
from app.repositories import (
    address_repository as address_repo,
    cart_repository as cart_repo,
    order_repository as repo,
)
from app.schemas.order import PAYMENT_METHODS


# ---- State machine -----------------------------------------------------------

ALLOWED_TRANSITIONS: dict[OrderStatusEnum, set[OrderStatusEnum]] = {
    OrderStatusEnum.pending: {OrderStatusEnum.confirmed, OrderStatusEnum.cancelled, OrderStatusEnum.rejected},
    OrderStatusEnum.confirmed: {OrderStatusEnum.accepted, OrderStatusEnum.cancelled, OrderStatusEnum.rejected},
    OrderStatusEnum.accepted: {OrderStatusEnum.processing, OrderStatusEnum.cancelled},
    OrderStatusEnum.processing: {OrderStatusEnum.dispatched, OrderStatusEnum.cancelled},
    OrderStatusEnum.dispatched: {OrderStatusEnum.out_for_delivery},
    OrderStatusEnum.out_for_delivery: {OrderStatusEnum.delivered},
    OrderStatusEnum.delivered: {OrderStatusEnum.refunded},
    OrderStatusEnum.cancelled: set(),
    OrderStatusEnum.rejected: set(),
    OrderStatusEnum.refunded: set(),
}

CUSTOMER_CANCELLABLE = {
    OrderStatusEnum.pending,
    OrderStatusEnum.confirmed,
    OrderStatusEnum.accepted,
    OrderStatusEnum.processing,
}


def _validate_transition(from_status: OrderStatusEnum, to_status: OrderStatusEnum) -> None:
    if to_status not in ALLOWED_TRANSITIONS.get(from_status, set()):
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status transition: {from_status.value} → {to_status.value}",
        )


# ---- Serialization -----------------------------------------------------------


def _serialize_address(address: AddressModel | None) -> dict | None:
    if not address:
        return None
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
    }


def _serialize_payment(order: OrderModel) -> dict | None:
    if not order.payments:
        return None
    latest = sorted(order.payments, key=lambda p: p.created_at, reverse=True)[0]
    return {
        "id": str(latest.id),
        "provider": latest.provider,
        "provider_payment_id": latest.provider_payment_id,
        "amount": int(latest.amount),
        "currency": latest.currency,
        "status": latest.status.value,
        "paid_at": latest.paid_at,
    }


def serialize_order(order: OrderModel) -> dict:
    items = [
        {
            "id": str(i.id),
            "product_id": str(i.product_id) if i.product_id else None,
            "variant_id": str(i.variant_id) if i.variant_id else None,
            "product_name": i.product_name,
            "sku": i.sku,
            "quantity": int(i.quantity),
            "unit_price": int(i.unit_price),
            "discount": int(i.discount),
            "tax": int(i.tax),
            "line_total": int(i.line_total),
        }
        for i in order.items
    ]
    history = [
        {
            "id": str(h.id),
            "from_status": h.from_status.value if h.from_status else None,
            "to_status": h.to_status.value if h.to_status else None,
            "changed_by": str(h.changed_by) if h.changed_by else None,
            "note": h.note,
            "created_at": h.created_at,
        }
        for h in sorted(order.status_history, key=lambda x: x.created_at)
    ]
    return {
        "id": str(order.id),
        "order_number": order.order_number,
        "user_id": str(order.user_id),
        "customer_name": order.profile.name if order.profile else None,
        "status": order.status.value,
        "subtotal": int(order.subtotal),
        "discount_total": int(order.discount_total),
        "tax_total": int(order.tax_total),
        "shipping_total": int(order.shipping_total),
        "grand_total": int(order.grand_total),
        "currency": order.currency,
        "placed_at": order.placed_at,
        "dispatched_at": order.dispatched_at,
        "delivered_at": order.delivered_at,
        "cancelled_at": order.cancelled_at,
        "expected_delivery_at": order.expected_delivery_at,
        "notes": order.notes,
        "shipping_address": _serialize_address(order.shipping_address),
        "billing_address": _serialize_address(order.billing_address),
        "items": items,
        "status_history": history,
        "payment": _serialize_payment(order),
    }


# ---- Helpers -----------------------------------------------------------------


def _generate_order_number() -> str:
    return f"ORD-{uuid.uuid4().hex[:8].upper()}"


def _compute_totals(items: list[dict]) -> dict:
    """Pricing logic for a freshly placed order.

    Currently: flat 18% GST, no discount, no shipping. Replace when coupon /
    shipping modules land.
    """
    subtotal = sum(i["unit_price"] * i["quantity"] for i in items)
    discount_total = 0
    shipping_total = 0
    tax_total = round((subtotal - discount_total) * 0.18)
    grand_total = subtotal - discount_total + tax_total + shipping_total
    return {
        "subtotal": subtotal,
        "discount_total": discount_total,
        "tax_total": tax_total,
        "shipping_total": shipping_total,
        "grand_total": grand_total,
    }


# ---- Place order -------------------------------------------------------------


async def place_order(
    db: AsyncSession,
    *,
    user_id: UUID,
    shipping_address_id: UUID,
    billing_address_id: UUID | None,
    payment_method: str,
    notes: str | None,
) -> dict:
    if payment_method not in PAYMENT_METHODS:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid payment method. Allowed: {', '.join(PAYMENT_METHODS)}",
        )

    shipping_address = await address_repo.get_by_id_for_user(db, user_id, shipping_address_id)
    if not shipping_address:
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="Shipping address not found")

    billing_address = None
    if billing_address_id is not None:
        billing_address = await address_repo.get_by_id_for_user(db, user_id, billing_address_id)
        if not billing_address:
            raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="Billing address not found")

    cart = await cart_repo.get_active_cart_for_user(db, user_id)
    if not cart or not cart.items:
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="Cart is empty")

    # Snapshot items
    snapshot_items: list[dict] = []
    for item in cart.items:
        product = item.product
        if not product:
            continue
        snapshot_items.append(
            {
                "product_id": item.product_id,
                "variant_id": item.variant_id,
                "product_name": product.name,
                "sku": product.sku,
                "quantity": int(item.quantity),
                "unit_price": int(item.unit_price),
                "discount": 0,
                "tax": 0,
            }
        )

    if not snapshot_items:
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="Cart has no valid items")

    totals = _compute_totals(snapshot_items)
    expected_delivery = datetime.now(timezone.utc) + timedelta(days=5)

    order = OrderModel(
        order_number=_generate_order_number(),
        user_id=user_id,
        billing_address_id=billing_address.id if billing_address else shipping_address.id,
        shipping_address_id=shipping_address.id,
        status=OrderStatusEnum.pending,
        subtotal=totals["subtotal"],
        discount_total=totals["discount_total"],
        tax_total=totals["tax_total"],
        shipping_total=totals["shipping_total"],
        grand_total=totals["grand_total"],
        currency="INR",
        expected_delivery_at=expected_delivery,
        notes=notes,
    )
    db.add(order)
    await db.flush()

    for snap in snapshot_items:
        line_total = snap["unit_price"] * snap["quantity"] - snap["discount"] + snap["tax"]
        db.add(
            OrderItemModel(
                order_id=order.id,
                product_id=snap["product_id"],
                variant_id=snap["variant_id"],
                product_name=snap["product_name"],
                sku=snap["sku"],
                quantity=snap["quantity"],
                unit_price=snap["unit_price"],
                discount=snap["discount"],
                tax=snap["tax"],
                line_total=line_total,
            )
        )

    # Initial status history
    await repo.add_status_history(
        db,
        order_id=order.id,
        from_status=None,
        to_status=OrderStatusEnum.pending,
        changed_by=user_id,
        note="Order placed",
    )

    # Stub payment record (provider field captures the method)
    await repo.add_payment(
        db, order_id=order.id, provider=payment_method, amount=totals["grand_total"]
    )

    # Decrement inventory (best-effort; consider SELECT FOR UPDATE for production)
    for snap in snapshot_items:
        if snap["variant_id"]:
            variant = (
                await db.execute(
                    select(ProductVariantModel).where(ProductVariantModel.id == snap["variant_id"])
                )
            ).scalar_one_or_none()
            if variant:
                variant.quantity_available = max(0, variant.quantity_available - snap["quantity"])
        else:
            product = (
                await db.execute(select(ProductModel).where(ProductModel.id == snap["product_id"]))
            ).scalar_one_or_none()
            if product:
                product.quantity_available = max(0, product.quantity_available - snap["quantity"])

    # Mark cart as ordered
    cart.status = CartStatusEnum.ordered
    await db.commit()

    refreshed = await repo.get_by_id(db, order.id)
    logger.info("Order placed order_id=%s number=%s user_id=%s", order.id, order.order_number, user_id)
    return serialize_order(refreshed)


# ---- Read --------------------------------------------------------------------


async def list_my_orders(
    db: AsyncSession, user_id: UUID, *, page: int, limit: int, status_filter: str | None
) -> dict:
    items, total = await repo.list_for_user(
        db, user_id, page=page, limit=limit, status_filter=status_filter
    )
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": [serialize_order(o) for o in items],
    }


async def get_my_order(db: AsyncSession, user_id: UUID, order_id: UUID) -> dict:
    order = await repo.get_by_id_for_user(db, user_id, order_id)
    if not order:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Order not found")
    return serialize_order(order)


async def list_all_orders(
    db: AsyncSession, *, page: int, limit: int, status_filter: str | None, search: str | None
) -> dict:
    items, total = await repo.list_all(
        db, page=page, limit=limit, status_filter=status_filter, search=search
    )
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": [serialize_order(o) for o in items],
    }


async def get_order_admin(db: AsyncSession, order_id: UUID) -> dict:
    order = await repo.get_by_id(db, order_id)
    if not order:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Order not found")
    return serialize_order(order)


# ---- Status transitions ------------------------------------------------------


def _parse_status(value: str) -> OrderStatusEnum:
    try:
        return OrderStatusEnum(value)
    except ValueError:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status value: {value}",
        )


async def update_status(
    db: AsyncSession,
    *,
    order_id: UUID,
    new_status: str,
    note: str | None,
    actor_id: UUID,
) -> dict:
    order = await repo.get_by_id(db, order_id)
    if not order:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Order not found")

    target = _parse_status(new_status)
    if target == order.status:
        return serialize_order(order)
    _validate_transition(order.status, target)

    from_status = order.status
    order.status = target
    now = datetime.now(timezone.utc)
    if target == OrderStatusEnum.dispatched:
        order.dispatched_at = now
    elif target == OrderStatusEnum.delivered:
        order.delivered_at = now
    elif target in {OrderStatusEnum.cancelled, OrderStatusEnum.rejected}:
        order.cancelled_at = now

    await repo.add_status_history(
        db,
        order_id=order.id,
        from_status=from_status,
        to_status=target,
        changed_by=actor_id,
        note=note,
    )
    await db.commit()
    refreshed = await repo.get_by_id(db, order.id)
    return serialize_order(refreshed)


async def customer_cancel(
    db: AsyncSession, *, user_id: UUID, order_id: UUID, reason: str
) -> dict:
    order = await repo.get_by_id_for_user(db, user_id, order_id)
    if not order:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.status not in CUSTOMER_CANCELLABLE:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel an order in status '{order.status.value}'",
        )
    return await update_status(
        db,
        order_id=order.id,
        new_status=OrderStatusEnum.cancelled.value,
        note=f"Cancelled by customer: {reason}",
        actor_id=user_id,
    )


async def delete_order(db: AsyncSession, order_id: UUID) -> None:
    order = await repo.get_by_id(db, order_id)
    if not order:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Order not found")
    await repo.delete_by_id(db, order_id)
    await db.commit()


# ---- Invoice (HTML for now; print-to-PDF in browser) -------------------------


def generate_invoice_html(order_data: dict) -> str:
    items_rows = "".join(
        f"""<tr>
            <td>{i['product_name']}</td>
            <td style="text-align:center">{i['quantity']}</td>
            <td style="text-align:right">₹{i['unit_price']:,}</td>
            <td style="text-align:right">₹{i['line_total']:,}</td>
        </tr>"""
        for i in order_data["items"]
    )
    ship = order_data.get("shipping_address") or {}
    ship_html = (
        f"{ship.get('full_name') or ''}<br>"
        f"{ship.get('line1') or ''}<br>"
        f"{ship.get('city') or ''}, {ship.get('state') or ''} - {ship.get('pincode') or ''}<br>"
        f"{ship.get('phone') or ''}"
    )
    payment = order_data.get("payment") or {}
    return f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<title>Invoice {order_data['order_number']}</title>
<style>
  body {{ font-family: -apple-system, "Segoe UI", sans-serif; max-width: 800px; margin: 40px auto; padding: 20px; color: #222; }}
  h1 {{ color: #0099cc; margin: 0; }}
  .row {{ display: flex; justify-content: space-between; gap: 40px; margin: 24px 0; }}
  table {{ width: 100%; border-collapse: collapse; margin: 24px 0; }}
  th, td {{ padding: 10px; border-bottom: 1px solid #eee; text-align: left; }}
  th {{ background: #f5f7fa; }}
  .totals {{ margin-top: 16px; text-align: right; font-size: 14px; }}
  .totals .grand {{ font-size: 18px; font-weight: bold; color: #0099cc; }}
  @media print {{ body {{ padding: 0; margin: 20px; }} }}
</style></head><body>
<h1>Spotless Solutions</h1>
<p style="color:#666">Tax Invoice</p>

<div class="row">
  <div>
    <strong>Invoice #</strong>: {order_data['order_number']}<br>
    <strong>Placed</strong>: {order_data['placed_at']}<br>
    <strong>Status</strong>: {order_data['status'].upper()}
  </div>
  <div>
    <strong>Bill To</strong><br>
    {ship_html}
  </div>
</div>

<table>
  <thead><tr><th>Item</th><th style="text-align:center">Qty</th><th style="text-align:right">Unit</th><th style="text-align:right">Total</th></tr></thead>
  <tbody>{items_rows}</tbody>
</table>

<div class="totals">
  Subtotal: ₹{order_data['subtotal']:,}<br>
  Discount: −₹{order_data['discount_total']:,}<br>
  GST (18%): ₹{order_data['tax_total']:,}<br>
  Shipping: ₹{order_data['shipping_total']:,}<br>
  <div class="grand">Total: ₹{order_data['grand_total']:,}</div>
</div>

<p style="margin-top:32px; color:#666; font-size:13px">
  Payment method: <strong>{(payment.get('provider') or 'N/A').upper()}</strong>
  · Payment status: <strong>{(payment.get('status') or 'pending').upper()}</strong>
</p>

<p style="margin-top:40px; font-size:12px; color:#999">
  Use your browser's "Print" option to save this invoice as a PDF.
</p>
</body></html>
"""

"""Admin dashboard aggregations.

Single-call, fully SQL-side so it stays fast at scale (e.g. 5k products / 20k
orders): plain COUNT/SUM and small GROUP BYs over indexed columns. The client
does the cheap shaping (pie %, currency formatting, count-up animation).
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import (
    CategoryModel,
    OrderItemModel,
    OrderModel,
    OrderStatusEnum,
    ProductModel,
    ProfileModel,
)


# Orders in these states are not counted as realized revenue / sales.
NON_REVENUE_STATUSES = (
    OrderStatusEnum.cancelled,
    OrderStatusEnum.rejected,
    OrderStatusEnum.refunded,
)

MONTHS_WINDOW = 6
_MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _month_buckets(now: datetime) -> list[tuple[int, int]]:
    """The last MONTHS_WINDOW (year, month) pairs, oldest first."""
    buckets: list[tuple[int, int]] = []
    y, m = now.year, now.month
    for _ in range(MONTHS_WINDOW):
        buckets.append((y, m))
        m -= 1
        if m == 0:
            m, y = 12, y - 1
    return list(reversed(buckets))


async def get_dashboard(db: AsyncSession) -> dict:
    now = datetime.now(timezone.utc)

    total_products = await db.scalar(select(func.count(ProductModel.id))) or 0
    total_users = await db.scalar(select(func.count(ProfileModel.id))) or 0
    total_orders = await db.scalar(select(func.count(OrderModel.id))) or 0

    ordered_amount = await db.scalar(select(func.coalesce(func.sum(OrderModel.grand_total), 0))) or 0
    realized_revenue = (
        await db.scalar(
            select(func.coalesce(func.sum(OrderModel.grand_total), 0)).where(
                OrderModel.status.notin_(NON_REVENUE_STATUSES)
            )
        )
        or 0
    )

    # ---- Monthly order counts (last 6 months) ----
    buckets = _month_buckets(now)
    window_start = datetime(buckets[0][0], buckets[0][1], 1, tzinfo=timezone.utc)
    month_key = func.to_char(OrderModel.placed_at, "YYYY-MM")
    month_rows = (
        await db.execute(
            select(month_key.label("mk"), func.count(OrderModel.id))
            .where(OrderModel.placed_at >= window_start)
            .group_by(month_key)
        )
    ).all()
    counts = {mk: int(c) for mk, c in month_rows}
    monthly_orders = [
        {
            "month": f"{y:04d}-{mo:02d}",
            "label": _MONTH_LABELS[mo - 1],
            "orders": counts.get(f"{y:04d}-{mo:02d}", 0),
        }
        for (y, mo) in buckets
    ]

    # ---- Sales by category (realized revenue per category) ----
    cat_rows = (
        await db.execute(
            select(
                CategoryModel.name,
                func.coalesce(func.sum(OrderItemModel.line_total), 0).label("rev"),
            )
            .join(ProductModel, OrderItemModel.product_id == ProductModel.id)
            .join(CategoryModel, ProductModel.category_id == CategoryModel.id)
            .join(OrderModel, OrderItemModel.order_id == OrderModel.id)
            .where(OrderModel.status.notin_(NON_REVENUE_STATUSES))
            .group_by(CategoryModel.name)
            .order_by(func.sum(OrderItemModel.line_total).desc())
        )
    ).all()
    sales_by_category = [{"name": name, "value": int(rev)} for name, rev in cat_rows]

    return {
        "totals": {
            "products": int(total_products),
            "users": int(total_users),
            "orders": int(total_orders),
            "revenue": int(realized_revenue),          # earned (excludes cancelled/rejected/refunded)
            "ordered_amount": int(ordered_amount),     # gross of all orders placed
        },
        "monthly_orders": monthly_orders,
        "sales_by_category": sales_by_category,
    }

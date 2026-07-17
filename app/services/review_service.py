"""Customer review submission + edit/delete + aggregate updates."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import logger
from app.models.models import (
    OrderStatusEnum,
    ProductModel,
    ProductReviewModel,
)
from app.repositories import order_repository as order_repo
from app.repositories import review_repository as repo


# ---- Validation -----------------------------------------------------------------


async def _validate_order_for_review(
    db: AsyncSession, *, user_id: UUID, order_id: UUID, product_id: UUID
) -> None:
    order = await order_repo.get_by_id_for_user(db, user_id, order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )
    if order.status != OrderStatusEnum.delivered:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You can only review products from delivered orders",
        )
    if not any(item.product_id == product_id for item in order.items):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This product is not part of the selected order",
        )


# ---- Aggregate updates ---------------------------------------------------------


async def _recompute_product_rating(db: AsyncSession, product_id: UUID) -> None:
    avg, count = await repo.aggregate_for_product(db, product_id)
    product = await db.get(ProductModel, product_id)
    if product is not None:
        product.avg_rating = round(avg, 1)
        product.rating_count = count


# ---- Serialization -------------------------------------------------------------


def serialize_review(review: ProductReviewModel) -> dict:
    return {
        "id": str(review.id),
        "product_id": str(review.product_id),
        "user_id": str(review.user_id),
        "order_id": str(review.order_id),
        "user_name": review.profile.name if review.profile else "Customer",
        "rating": int(review.rating),
        "body": review.body,
        "created_at": review.created_at,
        "updated_at": review.updated_at,
    }


# ---- Customer operations -------------------------------------------------------


async def submit_review(
    db: AsyncSession,
    *,
    user_id: UUID,
    order_id: UUID,
    product_id: UUID,
    rating: int,
    body: str | None,
) -> dict:
    await _validate_order_for_review(
        db, user_id=user_id, order_id=order_id, product_id=product_id
    )

    existing = await repo.get_for_user_product_order(
        db, user_id=user_id, product_id=product_id, order_id=order_id
    )
    if existing:
        await repo.update_review(db, existing, {"rating": rating, "body": body})
        review = existing
    else:
        review = await repo.create_review(
            db,
            {
                "user_id": user_id,
                "order_id": order_id,
                "product_id": product_id,
                "rating": rating,
                "body": body,
            },
        )

    await _recompute_product_rating(db, product_id)
    await db.commit()
    refreshed = await repo.get_by_id(db, review.id)
    logger.info(
        "Review submitted user_id=%s product_id=%s order_id=%s rating=%s",
        user_id, product_id, order_id, rating,
    )
    return serialize_review(refreshed)


async def update_my_review(
    db: AsyncSession, *, user_id: UUID, review_id: UUID, updates: dict
) -> dict:
    review = await repo.get_by_id(db, review_id)
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    if review.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="You can only edit your own reviews"
        )

    clean_updates = {k: v for k, v in updates.items() if v is not None}
    if not clean_updates:
        return serialize_review(review)

    await repo.update_review(db, review, clean_updates)
    if "rating" in clean_updates:
        await _recompute_product_rating(db, review.product_id)
    await db.commit()
    refreshed = await repo.get_by_id(db, review.id)
    return serialize_review(refreshed)


async def delete_my_review(
    db: AsyncSession, *, user_id: UUID, review_id: UUID
) -> None:
    review = await repo.get_by_id(db, review_id)
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    if review.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="You can only delete your own reviews"
        )

    product_id = review.product_id
    await repo.delete_review(db, review_id)
    await _recompute_product_rating(db, product_id)
    await db.commit()


async def list_my_reviews_for_order(
    db: AsyncSession, *, user_id: UUID, order_id: UUID
) -> list[dict]:
    items = await repo.list_by_user_order(db, user_id, order_id)
    return [serialize_review(r) for r in items]


# ---- Listing for product page / admin ------------------------------------------


async def list_reviews_for_product(
    db: AsyncSession,
    *,
    product_id: UUID,
    page: int,
    limit: int,
    sort: str = "top",
) -> dict:
    items, total = await repo.list_for_product(
        db, product_id, page=page, limit=limit, sort=sort
    )
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": [serialize_review(r) for r in items],
    }

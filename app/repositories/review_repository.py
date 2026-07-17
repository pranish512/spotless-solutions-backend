from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import ProductReviewModel


def _with_user():
    return select(ProductReviewModel).options(
        selectinload(ProductReviewModel.profile)
    )


async def get_by_id(db: AsyncSession, review_id: UUID) -> ProductReviewModel | None:
    result = await db.execute(_with_user().where(ProductReviewModel.id == review_id))
    return result.scalar_one_or_none()


async def get_for_user_product_order(
    db: AsyncSession, user_id: UUID, product_id: UUID, order_id: UUID
) -> ProductReviewModel | None:
    result = await db.execute(
        _with_user().where(
            ProductReviewModel.user_id == user_id,
            ProductReviewModel.product_id == product_id,
            ProductReviewModel.order_id == order_id,
        )
    )
    return result.scalar_one_or_none()


async def list_by_user_order(
    db: AsyncSession, user_id: UUID, order_id: UUID
) -> list[ProductReviewModel]:
    result = await db.execute(
        _with_user().where(
            ProductReviewModel.user_id == user_id,
            ProductReviewModel.order_id == order_id,
        )
    )
    return list(result.scalars().all())


async def list_for_product(
    db: AsyncSession,
    product_id: UUID,
    *,
    page: int,
    limit: int,
    sort: str,
) -> tuple[list[ProductReviewModel], int]:
    base = _with_user().where(ProductReviewModel.product_id == product_id)
    count_q = select(func.count(ProductReviewModel.id)).where(
        ProductReviewModel.product_id == product_id
    )

    if sort == "top":
        # Top-rated first; ties broken by recency.
        base = base.order_by(
            ProductReviewModel.rating.desc(),
            ProductReviewModel.created_at.desc(),
        )
    elif sort == "lowest":
        base = base.order_by(
            ProductReviewModel.rating.asc(),
            ProductReviewModel.created_at.desc(),
        )
    else:  # "newest" / default
        base = base.order_by(ProductReviewModel.created_at.desc())

    offset = max(page - 1, 0) * limit
    items = (
        await db.execute(base.offset(offset).limit(limit))
    ).scalars().all()
    total = (await db.execute(count_q)).scalar() or 0
    return list(items), int(total)


async def create_review(db: AsyncSession, data: dict) -> ProductReviewModel:
    review = ProductReviewModel(**data)
    db.add(review)
    await db.flush()
    return review


async def update_review(
    db: AsyncSession, review: ProductReviewModel, data: dict
) -> ProductReviewModel:
    for key, value in data.items():
        setattr(review, key, value)
    await db.flush()
    return review


async def delete_review(db: AsyncSession, review_id: UUID) -> None:
    await db.execute(
        delete(ProductReviewModel).where(ProductReviewModel.id == review_id)
    )


async def aggregate_for_product(
    db: AsyncSession, product_id: UUID
) -> tuple[float, int]:
    result = await db.execute(
        select(
            func.coalesce(func.avg(ProductReviewModel.rating), 0).label("avg"),
            func.count(ProductReviewModel.id).label("count"),
        ).where(ProductReviewModel.product_id == product_id)
    )
    row = result.first()
    return float(row.avg or 0), int(row.count or 0)

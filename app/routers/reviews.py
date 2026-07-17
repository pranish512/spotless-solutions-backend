from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_permission
from app.db.database import get_db
from app.models.models import AppScreenEnum, ProductModel
from app.schemas.review import ReviewCreate, ReviewUpdate
from app.services import review_service
from app.utils.responses import list_response, success_response


# Customer endpoints — submit/edit/delete own reviews
customer_router = APIRouter(prefix="/user", tags=["customer reviews"])


@customer_router.post(
    "/orders/{order_id}/items/{product_id}/review",
    status_code=status.HTTP_201_CREATED,
)
async def submit_review(
    order_id: UUID,
    product_id: UUID,
    payload: ReviewCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await review_service.submit_review(
        db,
        user_id=current_user.id,
        order_id=order_id,
        product_id=product_id,
        rating=payload.rating,
        body=payload.body,
    )
    return success_response("Review submitted successfully", data)


@customer_router.put("/reviews/{review_id}")
async def update_my_review(
    review_id: UUID,
    payload: ReviewUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await review_service.update_my_review(
        db,
        user_id=current_user.id,
        review_id=review_id,
        updates=payload.model_dump(exclude_unset=True),
    )
    return success_response("Review updated successfully", data)


@customer_router.delete("/reviews/{review_id}")
async def delete_my_review(
    review_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    await review_service.delete_my_review(
        db, user_id=current_user.id, review_id=review_id
    )
    return success_response("Review deleted successfully")


@customer_router.get("/orders/{order_id}/reviews")
async def list_my_reviews_for_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    items = await review_service.list_my_reviews_for_order(
        db, user_id=current_user.id, order_id=order_id
    )
    return success_response("Reviews fetched successfully", items)


# Public — reviews for a product (top-rated first)
public_router = APIRouter(tags=["public reviews"])


@public_router.get("/products/{slug}/reviews")
async def list_public_reviews(
    slug: str,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort: str = Query("top", description="top | newest | lowest"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(
        select(ProductModel.id).where(
            ProductModel.slug == slug, ProductModel.active.is_(True)
        )
    )
    product_id = result.scalar_one_or_none()
    if product_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    data = await review_service.list_reviews_for_product(
        db, product_id=product_id, page=page, limit=limit, sort=sort
    )
    return list_response(
        "Reviews fetched successfully",
        data["total"],
        data["page"],
        data["limit"],
        data["items"],
    )


# Admin — paginated list of reviews for a product (newest first)
admin_router = APIRouter(prefix="/admin", tags=["admin reviews"])


@admin_router.get(
    "/products/{product_id}/reviews",
    dependencies=[Depends(require_permission(AppScreenEnum.products, "read"))],
)
async def admin_list_reviews(
    product_id: UUID,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort: str = Query("newest", description="top | newest | lowest"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    data = await review_service.list_reviews_for_product(
        db, product_id=product_id, page=page, limit=limit, sort=sort
    )
    return list_response(
        "Reviews fetched successfully",
        data["total"],
        data["page"],
        data["limit"],
        data["items"],
    )

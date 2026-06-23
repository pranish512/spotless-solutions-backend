from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.database import get_db
from app.schemas.wishlist import WishlistAdd
from app.services import wishlist_service
from app.utils.responses import list_response, success_response


router = APIRouter(prefix="/user/wishlist", tags=["wishlist"])


@router.get("")
async def list_wishlist(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    result = await wishlist_service.list_wishlist(
        db, current_user.id, page=page, limit=limit
    )
    return list_response(
        "Wishlist fetched successfully",
        result["total"],
        result["page"],
        result["limit"],
        result["items"],
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def add_to_wishlist(
    payload: WishlistAdd,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    try:
        product_id = UUID(payload.product_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid product id")
    data = await wishlist_service.add_to_wishlist(db, current_user.id, product_id)
    return success_response("Added to wishlist", data)


@router.delete("/product/{product_id}")
async def remove_from_wishlist(
    product_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    await wishlist_service.remove_from_wishlist(db, current_user.id, product_id)
    return success_response("Removed from wishlist")


@router.delete("")
async def clear_wishlist(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    count = await wishlist_service.clear_wishlist(db, current_user.id)
    return success_response(f"Cleared {count} wishlist items", {"removed": count})

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import decode_token
from app.db.database import get_db
from app.models.models import CartModel, ProfileModel, UserStatusEnum
from app.repositories import auth_repository as auth_repo
from app.schemas.cart import CartItemAdd, CartItemUpdate, CartMergeRequest
from app.services import cart_service
from app.utils.responses import success_response


router = APIRouter(prefix="/cart", tags=["cart"])


# ---- Cart resolution dependency ---------------------------------------------


async def resolve_cart_context(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> tuple[CartModel, ProfileModel | None]:
    """Resolve the active cart for either an authenticated user or a guest session.

    Priority:
      1. Valid Bearer token → user cart
      2. X-Session-Id header → guest cart
      3. Neither → 400
    """
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = decode_token(token, expected_type="access")
            user_id = UUID(payload["sub"])
            user = await auth_repo.get_user_by_id(db, user_id)
            if user and user.status == UserStatusEnum.active:
                cart = await cart_service.get_or_create_cart_for_user(db, user.id)
                return cart, user
        except (ValueError, KeyError):
            pass

    session_id = request.headers.get("x-session-id")
    if session_id and session_id.strip():
        cart = await cart_service.get_or_create_guest_cart(db, session_id.strip())
        return cart, None

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Authorization or X-Session-Id header is required",
    )


# ---- Endpoints ---------------------------------------------------------------


@router.get("")
async def get_cart(
    db: AsyncSession = Depends(get_db),
    context: tuple = Depends(resolve_cart_context),
) -> dict:
    cart, _ = context
    return success_response("Cart fetched successfully", cart_service.serialize_cart(cart))


@router.post("/items", status_code=status.HTTP_201_CREATED)
async def add_cart_item(
    payload: CartItemAdd,
    db: AsyncSession = Depends(get_db),
    context: tuple = Depends(resolve_cart_context),
) -> dict:
    cart, _ = context
    try:
        product_id = UUID(payload.product_id)
        variant_id = UUID(payload.variant_id) if payload.variant_id else None
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid product or variant id")

    await cart_service.add_item(
        db,
        cart,
        product_id=product_id,
        variant_id=variant_id,
        quantity=payload.quantity,
    )
    await db.commit()
    refreshed = await cart_service.get_or_create_cart_for_user(db, cart.user_id) if cart.user_id else await cart_service.get_or_create_guest_cart(db, cart.session_id)
    return success_response("Item added to cart", cart_service.serialize_cart(refreshed))


@router.get("/items/{item_id}")
async def get_cart_item(
    item_id: UUID,
    db: AsyncSession = Depends(get_db),
    context: tuple = Depends(resolve_cart_context),
) -> dict:
    cart, _ = context
    from app.repositories import cart_repository as repo
    item = await repo.get_item_by_id(db, item_id)
    if not item or item.cart_id != cart.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")
    return success_response("Cart item fetched", cart_service.serialize_item(item))


@router.patch("/items/{item_id}")
async def update_cart_item(
    item_id: UUID,
    payload: CartItemUpdate,
    db: AsyncSession = Depends(get_db),
    context: tuple = Depends(resolve_cart_context),
) -> dict:
    cart, _ = context
    variant_id_set = "variant_id" in payload.model_fields_set
    variant_uuid: UUID | None = None
    if variant_id_set and payload.variant_id is not None:
        try:
            variant_uuid = UUID(payload.variant_id)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid variant id")

    await cart_service.update_item(
        db,
        cart,
        item_id,
        quantity=payload.quantity,
        variant_id=variant_uuid,
        variant_id_set=variant_id_set,
    )
    await db.commit()
    refreshed = await cart_service.get_or_create_cart_for_user(db, cart.user_id) if cart.user_id else await cart_service.get_or_create_guest_cart(db, cart.session_id)
    return success_response("Cart item updated", cart_service.serialize_cart(refreshed))


@router.delete("/items/{item_id}")
async def delete_cart_item(
    item_id: UUID,
    db: AsyncSession = Depends(get_db),
    context: tuple = Depends(resolve_cart_context),
) -> dict:
    cart, _ = context
    await cart_service.remove_item(db, cart, item_id)
    await db.commit()
    refreshed = await cart_service.get_or_create_cart_for_user(db, cart.user_id) if cart.user_id else await cart_service.get_or_create_guest_cart(db, cart.session_id)
    return success_response("Cart item removed", cart_service.serialize_cart(refreshed))


@router.delete("")
async def clear_cart_endpoint(
    db: AsyncSession = Depends(get_db),
    context: tuple = Depends(resolve_cart_context),
) -> dict:
    cart, _ = context
    await cart_service.clear_cart(db, cart)
    await db.commit()
    refreshed = await cart_service.get_or_create_cart_for_user(db, cart.user_id) if cart.user_id else await cart_service.get_or_create_guest_cart(db, cart.session_id)
    return success_response("Cart cleared", cart_service.serialize_cart(refreshed))


@router.post("/merge")
async def merge_cart_endpoint(
    payload: CartMergeRequest,
    db: AsyncSession = Depends(get_db),
    context: tuple = Depends(resolve_cart_context),
) -> dict:
    """Explicit merge endpoint. The /auth/login endpoint already merges automatically
    when the X-Session-Id header is present; this is here for cases where a session
    becomes available after login (e.g., remembered devices)."""
    cart, user = context
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Login required to merge a guest cart",
        )
    merged = await cart_service.merge_guest_cart_into_user(
        db, user_id=user.id, session_id=payload.session_id
    )
    await db.commit()
    refreshed = await cart_service.get_or_create_cart_for_user(db, user.id)
    return success_response("Cart merged successfully", cart_service.serialize_cart(refreshed))

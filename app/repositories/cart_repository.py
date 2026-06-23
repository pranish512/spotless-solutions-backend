from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import CartItemModel, CartModel, CartStatusEnum


def _cart_with_items_query():
    # populate_existing forces the eagerly-loaded relationships (items + each item's
    # product/variant) to be REFRESHED when the cart is already in the session's
    # identity map. Without it, a re-fetch after add/update/remove within the same
    # request returns the stale `.items` collection (the mutation isn't reflected),
    # so the API responds with a cart missing the just-made change — the client then
    # appears to need a second click / a page refresh. See app/routers/cart.py.
    return (
        select(CartModel)
        .options(
            selectinload(CartModel.items).selectinload(CartItemModel.product),
            selectinload(CartModel.items).selectinload(CartItemModel.variant),
        )
        .execution_options(populate_existing=True)
    )


async def get_active_cart_for_user(db: AsyncSession, user_id: UUID) -> CartModel | None:
    result = await db.execute(
        _cart_with_items_query().where(
            CartModel.user_id == user_id,
            CartModel.status == CartStatusEnum.active,
        )
    )
    return result.scalar_one_or_none()


async def get_active_cart_for_session(db: AsyncSession, session_id: str) -> CartModel | None:
    result = await db.execute(
        _cart_with_items_query().where(
            CartModel.session_id == session_id,
            CartModel.user_id.is_(None),
            CartModel.status == CartStatusEnum.active,
        )
    )
    return result.scalar_one_or_none()


async def get_cart_by_id(db: AsyncSession, cart_id: UUID) -> CartModel | None:
    result = await db.execute(_cart_with_items_query().where(CartModel.id == cart_id))
    return result.scalar_one_or_none()


async def find_item(
    db: AsyncSession,
    *,
    cart_id: UUID,
    product_id: UUID,
    variant_id: UUID | None,
) -> CartItemModel | None:
    query = select(CartItemModel).where(
        CartItemModel.cart_id == cart_id,
        CartItemModel.product_id == product_id,
    )
    if variant_id is None:
        query = query.where(CartItemModel.variant_id.is_(None))
    else:
        query = query.where(CartItemModel.variant_id == variant_id)
    result = await db.execute(query)
    return result.scalar_one_or_none()


async def get_item_by_id(db: AsyncSession, item_id: UUID) -> CartItemModel | None:
    result = await db.execute(
        select(CartItemModel)
        .options(
            selectinload(CartItemModel.product),
            selectinload(CartItemModel.variant),
        )
        .where(CartItemModel.id == item_id)
    )
    return result.scalar_one_or_none()

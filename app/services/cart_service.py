"""Cart lifecycle + guest→user merge logic."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import logger
from app.models.models import (
    CartItemModel,
    CartModel,
    CartStatusEnum,
    ProductModel,
    ProductVariantModel,
)
from app.repositories import cart_repository as repo


# ---- Cart resolution ----------------------------------------------------------


async def get_or_create_cart_for_user(db: AsyncSession, user_id: UUID) -> CartModel:
    cart = await repo.get_active_cart_for_user(db, user_id)
    if cart:
        return cart
    cart = CartModel(user_id=user_id, status=CartStatusEnum.active)
    db.add(cart)
    await db.flush()
    await db.refresh(cart, attribute_names=["items"])
    return cart


async def get_or_create_guest_cart(db: AsyncSession, session_id: str) -> CartModel:
    cart = await repo.get_active_cart_for_session(db, session_id)
    if cart:
        return cart
    cart = CartModel(session_id=session_id, status=CartStatusEnum.active)
    db.add(cart)
    await db.flush()
    await db.refresh(cart, attribute_names=["items"])
    return cart


# ---- Pricing helpers ---------------------------------------------------------


async def _resolve_product_and_price(
    db: AsyncSession, product_id: UUID, variant_id: UUID | None
) -> tuple[ProductModel, ProductVariantModel | None, int]:
    product = (await db.execute(select(ProductModel).where(ProductModel.id == product_id))).scalar_one_or_none()
    if not product or not product.active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    variant: ProductVariantModel | None = None
    if variant_id is not None:
        variant = (
            await db.execute(select(ProductVariantModel).where(ProductVariantModel.id == variant_id))
        ).scalar_one_or_none()
        if not variant or variant.product_id != product.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Variant does not belong to the given product",
            )

    unit_price = variant.selling_price if variant else product.selling_price
    return product, variant, int(unit_price)


# ---- Cart item operations ----------------------------------------------------


async def add_item(
    db: AsyncSession,
    cart: CartModel,
    *,
    product_id: UUID,
    variant_id: UUID | None,
    quantity: int,
) -> CartItemModel:
    _, _, unit_price = await _resolve_product_and_price(db, product_id, variant_id)

    existing = await repo.find_item(
        db, cart_id=cart.id, product_id=product_id, variant_id=variant_id
    )
    if existing:
        existing.quantity = existing.quantity + quantity
        existing.unit_price = unit_price
        await db.flush()
        return existing

    item = CartItemModel(
        cart_id=cart.id,
        product_id=product_id,
        variant_id=variant_id,
        quantity=quantity,
        unit_price=unit_price,
    )
    db.add(item)
    await db.flush()
    return item


async def update_item(
    db: AsyncSession,
    cart: CartModel,
    item_id: UUID,
    *,
    quantity: int | None,
    variant_id: UUID | None,
    variant_id_set: bool,
) -> CartItemModel:
    item = await repo.get_item_by_id(db, item_id)
    if not item or item.cart_id != cart.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")

    target_variant_id = variant_id if variant_id_set else item.variant_id

    # Re-price if the variant changed
    if variant_id_set and target_variant_id != item.variant_id:
        # Check for conflict with another row covering the same product+variant
        conflict = await repo.find_item(
            db, cart_id=cart.id, product_id=item.product_id, variant_id=target_variant_id
        )
        if conflict and conflict.id != item.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another cart item already exists for this product/variant combination",
            )
        _, _, unit_price = await _resolve_product_and_price(db, item.product_id, target_variant_id)
        item.variant_id = target_variant_id
        item.unit_price = unit_price

    if quantity is not None:
        item.quantity = quantity

    await db.flush()
    return item


async def remove_item(db: AsyncSession, cart: CartModel, item_id: UUID) -> None:
    item = await repo.get_item_by_id(db, item_id)
    if not item or item.cart_id != cart.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")
    await db.delete(item)
    await db.flush()


async def clear_cart(db: AsyncSession, cart: CartModel) -> None:
    for item in list(cart.items):
        await db.delete(item)
    await db.flush()


# ---- Merge guest cart into user cart -----------------------------------------


async def merge_guest_cart_into_user(
    db: AsyncSession, *, user_id: UUID, session_id: str | None
) -> CartModel:
    """Idempotent merge. Safe to call on every login. Returns the user's active cart."""
    user_cart = await repo.get_active_cart_for_user(db, user_id)
    if not session_id:
        return user_cart or await get_or_create_cart_for_user(db, user_id)

    guest_cart = await repo.get_active_cart_for_session(db, session_id)
    if not guest_cart:
        return user_cart or await get_or_create_cart_for_user(db, user_id)

    # Case 1 — no user cart yet: adopt the guest cart
    if not user_cart:
        guest_cart.user_id = user_id
        guest_cart.session_id = None
        await db.flush()
        return guest_cart

    # Case 2 — merge guest items into user cart, dedup by (product, variant)
    existing_index: dict[tuple, CartItemModel] = {
        (item.product_id, item.variant_id): item for item in user_cart.items
    }
    for guest_item in list(guest_cart.items):
        key = (guest_item.product_id, guest_item.variant_id)
        if key in existing_index:
            existing = existing_index[key]
            existing.quantity = existing.quantity + guest_item.quantity
            existing.unit_price = guest_item.unit_price
            await db.delete(guest_item)
        else:
            guest_item.cart_id = user_cart.id
            existing_index[key] = guest_item

    guest_cart.status = CartStatusEnum.abandoned
    guest_cart.session_id = None
    await db.flush()
    return user_cart


# ---- Serialization -----------------------------------------------------------


def serialize_item(item: CartItemModel) -> dict:
    product = item.product
    return {
        "id": str(item.id),
        "product_id": str(item.product_id),
        "variant_id": str(item.variant_id) if item.variant_id else None,
        "product_name": product.name if product else "",
        "product_slug": product.slug if product else None,
        "product_image": (product.image if product else None) or None,
        "quantity": item.quantity,
        "unit_price": int(item.unit_price),
        "line_total": int(item.unit_price) * int(item.quantity),
    }


def serialize_cart(cart: CartModel) -> dict:
    items = [serialize_item(i) for i in cart.items]
    subtotal = sum(i["line_total"] for i in items)
    return {
        "id": str(cart.id),
        "user_id": str(cart.user_id) if cart.user_id else None,
        "session_id": cart.session_id,
        "status": cart.status.value,
        "items": items,
        "item_count": sum(i["quantity"] for i in items),
        "subtotal": subtotal,
        "currency": "INR",
    }

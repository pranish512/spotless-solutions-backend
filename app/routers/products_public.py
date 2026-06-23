"""Public catalog reads — products, categories, tags."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.database import get_db
from app.models.models import (
    CategoryModel,
    ProductImageModel,
    ProductModel,
    ProductTagModel,
    ProductVariantModel,
    TagModel,
)
from app.utils.responses import list_response, success_response
from app.utils.storage import get_public_url


router = APIRouter(tags=["public catalog"])


# ---------------- Serializers ----------------

def _serialize_image(image: ProductImageModel) -> dict:
    return {
        "id": str(image.id),
        "url": get_public_url(image.url) or "",
        "alt": image.alt or "",
        "sort_order": image.sort_order,
    }


def _serialize_variant(variant: ProductVariantModel) -> dict:
    return {
        "id": str(variant.id),
        "sku": variant.sku,
        "size": variant.size,
        "volume": variant.volume,
        "color": variant.color,
        "selling_price": int(variant.selling_price),
        "quantity_available": int(variant.quantity_available),
        "image": get_public_url(variant.image),
        "active": variant.active,
    }


def _product_summary(product: ProductModel) -> dict:
    """Light shape for listings."""
    return {
        "id": str(product.id),
        "name": product.name,
        "slug": product.slug,
        "category": product.category.name if product.category else None,
        "category_slug": product.category.slug if product.category else None,
        "image": get_public_url(product.image),
        "actual_price": int(product.actual_price),
        "selling_price": int(product.selling_price),
        "discount_percent": int(product.discount_percent),
        "quantity_available": int(product.quantity_available),
        "avg_rating": float(product.avg_rating or 0),
        "rating_count": int(product.rating_count),
        "show_rating": product.show_rating,
        "in_stock": int(product.quantity_available) > 0,
        "active": product.active,
    }


def _product_detail(product: ProductModel) -> dict:
    """Full shape for the product page."""
    images = [
        _serialize_image(i)
        for i in sorted(product.images, key=lambda x: (x.sort_order or 0))
    ]
    tag_names = [pt.tag.name for pt in product.product_tags if pt.tag]
    return {
        **_product_summary(product),
        "description": product.description or "",
        "highlights": list(product.highlights or []),
        "sku": product.sku,
        "manufacturer": product.manufacturer,
        "hsn": product.hsn,
        "gst_percent": int(product.gst_percent),
        "video_demo": get_public_url(product.video_demo),
        "images": images,
        "variants": [_serialize_variant(v) for v in product.variants if v.active],
        "tags": tag_names,
        "enable_rating": product.enable_rating,
        "product_type": product.product_type.value,
    }


def _serialize_category(category: CategoryModel) -> dict:
    return {
        "id": str(category.id),
        "name": category.name,
        "slug": category.slug,
        "icon": get_public_url(category.icon),
        "parent_id": str(category.parent_id) if category.parent_id else None,
        "sort_order": category.sort_order,
    }


def _serialize_tag(tag: TagModel) -> dict:
    return {
        "id": str(tag.id),
        "name": tag.name,
        "icon": tag.icon,
        "color": tag.color,
        "show_in_navbar": tag.show_in_navbar,
    }


# ---------------- Endpoints ----------------


@router.get("/products")
async def list_products(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    search: str | None = None,
    category: str | None = Query(default=None, description="category slug"),
    tag: str | None = Query(default=None, description="tag name"),
    sort: str | None = Query(default=None, description="price_asc | price_desc | rating | newest"),
    min_price: int | None = Query(default=None, ge=0),
    max_price: int | None = Query(default=None, ge=0),
    featured: bool | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    base = (
        select(ProductModel)
        .options(selectinload(ProductModel.category))
        .where(ProductModel.active.is_(True))
    )
    count_query = select(func.count(ProductModel.id)).where(ProductModel.active.is_(True))

    if search:
        like = f"%{search.lower()}%"
        base = base.where(func.lower(ProductModel.name).like(like))
        count_query = count_query.where(func.lower(ProductModel.name).like(like))

    if category:
        base = base.join(CategoryModel, ProductModel.category_id == CategoryModel.id).where(
            CategoryModel.slug == category
        )
        count_query = (
            count_query.join(CategoryModel, ProductModel.category_id == CategoryModel.id).where(
                CategoryModel.slug == category
            )
        )

    if tag:
        base = base.join(ProductTagModel, ProductModel.id == ProductTagModel.product_id).join(
            TagModel, ProductTagModel.tag_id == TagModel.id
        ).where(TagModel.name == tag)
        count_query = (
            count_query.join(ProductTagModel, ProductModel.id == ProductTagModel.product_id)
            .join(TagModel, ProductTagModel.tag_id == TagModel.id)
            .where(TagModel.name == tag)
        )

    if min_price is not None:
        base = base.where(ProductModel.selling_price >= min_price)
        count_query = count_query.where(ProductModel.selling_price >= min_price)
    if max_price is not None:
        base = base.where(ProductModel.selling_price <= max_price)
        count_query = count_query.where(ProductModel.selling_price <= max_price)

    sort_map = {
        "price_asc": ProductModel.selling_price.asc(),
        "price_desc": ProductModel.selling_price.desc(),
        "rating": ProductModel.avg_rating.desc(),
        "newest": ProductModel.created_at.desc(),
    }
    order = sort_map.get(sort or "newest", ProductModel.created_at.desc())
    if featured:
        # Featured = top-discount + recent. Cheap heuristic until a real flag exists.
        order = ProductModel.discount_percent.desc()

    offset = max(page - 1, 0) * limit
    items = (
        await db.execute(base.order_by(order).offset(offset).limit(limit))
    ).scalars().all()
    total = (await db.execute(count_query)).scalar() or 0

    return list_response(
        "Products fetched successfully",
        int(total),
        page,
        limit,
        [_product_summary(p) for p in items],
    )


@router.get("/products/{slug}")
async def get_product_by_slug(slug: str, db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(
        select(ProductModel)
        .options(
            selectinload(ProductModel.category),
            selectinload(ProductModel.images),
            selectinload(ProductModel.variants),
            selectinload(ProductModel.product_tags).selectinload(ProductTagModel.tag),
        )
        .where(ProductModel.slug == slug, ProductModel.active.is_(True))
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return success_response("Product fetched successfully", _product_detail(product))


@router.get("/categories")
async def list_categories(db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(
        select(CategoryModel)
        .where(CategoryModel.active.is_(True))
        .order_by(CategoryModel.sort_order.asc(), CategoryModel.name.asc())
    )
    items = result.scalars().all()
    return list_response(
        "Categories fetched successfully",
        len(items),
        1,
        len(items) or 1,
        [_serialize_category(c) for c in items],
    )


@router.get("/tags")
async def list_tags(
    navbar: bool | None = Query(default=None, description="only return tags flagged for the navbar (max 3)"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    query = select(TagModel).where(TagModel.active.is_(True))
    if navbar:
        query = query.where(TagModel.show_in_navbar.is_(True))
    query = query.order_by(TagModel.name.asc())
    if navbar:
        query = query.limit(3)
    items = (await db.execute(query)).scalars().all()
    return list_response(
        "Tags fetched successfully",
        len(items),
        1,
        len(items) or 1,
        [_serialize_tag(t) for t in items],
    )

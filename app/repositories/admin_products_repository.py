from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import (
    ProductBundleItemModel,
    ProductImageModel,
    ProductModel,
    ProductTagModel,
    ProductTypeEnum,
    ProductVariantModel,
)


def _page_offset(page: int, limit: int) -> int:
    return (page - 1) * limit


async def create_product(db: AsyncSession, data: dict) -> ProductModel:
    product = ProductModel(**data)
    db.add(product)
    await db.flush()
    return product


async def get_product(db: AsyncSession, product_id: UUID) -> ProductModel | None:
    result = await db.execute(
        select(ProductModel)
        .options(
            selectinload(ProductModel.variants),
            selectinload(ProductModel.images),
            selectinload(ProductModel.product_tags),
            selectinload(ProductModel.bundle_items),
        )
        .where(ProductModel.id == product_id)
    )
    return result.scalar_one_or_none()


async def list_products(
    db: AsyncSession,
    page: int,
    limit: int,
    search: str | None,
    active: bool | None,
    category_id: UUID | None,
    product_type: ProductTypeEnum | None,
    tag_id: UUID | None,
) -> tuple[int, list[ProductModel]]:
    query = select(ProductModel)
    count_query = select(func.count()).select_from(ProductModel)
    filters = []
    if tag_id:
        query = query.join(ProductTagModel, ProductModel.id == ProductTagModel.product_id)
        count_query = count_query.join(ProductTagModel, ProductModel.id == ProductTagModel.product_id)
        filters.append(ProductTagModel.tag_id == tag_id)
    if search:
        filters.append(or_(ProductModel.name.ilike(f"%{search}%"), ProductModel.slug.ilike(f"%{search}%"), ProductModel.sku.ilike(f"%{search}%")))
    if active is not None:
        filters.append(ProductModel.active == active)
    if category_id:
        filters.append(ProductModel.category_id == category_id)
    if product_type:
        filters.append(ProductModel.product_type == product_type)
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)
    total = await db.scalar(count_query)
    result = await db.execute(query.order_by(ProductModel.created_at.desc()).offset(_page_offset(page, limit)).limit(limit))
    return total or 0, list(result.scalars().unique().all())


async def replace_product_tags(db: AsyncSession, product_id: UUID, tag_ids: list[UUID]) -> None:
    result = await db.execute(select(ProductTagModel).where(ProductTagModel.product_id == product_id))
    for row in result.scalars().all():
        await db.delete(row)
    for tag_id in tag_ids:
        db.add(ProductTagModel(product_id=product_id, tag_id=tag_id))


async def replace_variants(db: AsyncSession, product_id: UUID, variants: list[dict]) -> None:
    result = await db.execute(select(ProductVariantModel).where(ProductVariantModel.product_id == product_id))
    for row in result.scalars().all():
        await db.delete(row)
    for variant in variants:
        db.add(ProductVariantModel(product_id=product_id, **variant))


async def replace_images(db: AsyncSession, product_id: UUID, images: list[dict]) -> None:
    result = await db.execute(select(ProductImageModel).where(ProductImageModel.product_id == product_id))
    for row in result.scalars().all():
        await db.delete(row)
    for image in images:
        db.add(ProductImageModel(product_id=product_id, **image))


async def replace_bundle_items(db: AsyncSession, product_id: UUID, items: list[dict]) -> None:
    result = await db.execute(select(ProductBundleItemModel).where(ProductBundleItemModel.bundle_id == product_id))
    for row in result.scalars().all():
        await db.delete(row)
    for item in items:
        db.add(ProductBundleItemModel(bundle_id=product_id, **item))


async def delete_product(db: AsyncSession, product: ProductModel) -> None:
    await db.delete(product)

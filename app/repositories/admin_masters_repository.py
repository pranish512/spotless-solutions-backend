from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import BranchModel, CategoryModel, TagModel, UserStatusEnum, UserTypeModel


def _page_offset(page: int, limit: int) -> int:
    return (page - 1) * limit


async def create_user_type(db: AsyncSession, data: dict) -> UserTypeModel:
    item = UserTypeModel(**data)
    db.add(item)
    await db.flush()
    return item


async def list_user_types(
    db: AsyncSession,
    page: int,
    limit: int,
    search: str | None,
    status: UserStatusEnum | None,
    kind: str | None,
) -> tuple[int, list[UserTypeModel]]:
    query = select(UserTypeModel)
    count_query = select(func.count()).select_from(UserTypeModel)
    filters = []
    if search:
        filters.append(UserTypeModel.name.ilike(f"%{search}%"))
    if status:
        filters.append(UserTypeModel.status == status)
    if kind:
        filters.append(UserTypeModel.kind == kind)
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)
    total = await db.scalar(count_query)
    result = await db.execute(query.order_by(UserTypeModel.created_at.desc()).offset(_page_offset(page, limit)).limit(limit))
    return total or 0, list(result.scalars().all())


async def get_user_type(db: AsyncSession, item_id: UUID) -> UserTypeModel | None:
    return await db.get(UserTypeModel, item_id)


async def create_branch(db: AsyncSession, data: dict) -> BranchModel:
    item = BranchModel(**data)
    db.add(item)
    await db.flush()
    return item


async def list_branches(
    db: AsyncSession,
    page: int,
    limit: int,
    search: str | None,
    status: UserStatusEnum | None,
) -> tuple[int, list[BranchModel]]:
    query = select(BranchModel)
    count_query = select(func.count()).select_from(BranchModel)
    filters = []
    if search:
        filters.append(BranchModel.name.ilike(f"%{search}%"))
    if status:
        filters.append(BranchModel.status == status)
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)
    total = await db.scalar(count_query)
    result = await db.execute(query.order_by(BranchModel.created_at.desc()).offset(_page_offset(page, limit)).limit(limit))
    return total or 0, list(result.scalars().all())


async def get_branch(db: AsyncSession, item_id: UUID) -> BranchModel | None:
    return await db.get(BranchModel, item_id)


async def create_tag(db: AsyncSession, data: dict) -> TagModel:
    item = TagModel(**data)
    db.add(item)
    await db.flush()
    return item


async def list_tags(
    db: AsyncSession,
    page: int,
    limit: int,
    search: str | None,
    active: bool | None,
) -> tuple[int, list[TagModel]]:
    query = select(TagModel)
    count_query = select(func.count()).select_from(TagModel)
    filters = []
    if search:
        filters.append(TagModel.name.ilike(f"%{search}%"))
    if active is not None:
        filters.append(TagModel.active == active)
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)
    total = await db.scalar(count_query)
    result = await db.execute(query.order_by(TagModel.created_at.desc()).offset(_page_offset(page, limit)).limit(limit))
    return total or 0, list(result.scalars().all())


async def get_tag(db: AsyncSession, item_id: UUID) -> TagModel | None:
    return await db.get(TagModel, item_id)


async def create_category(db: AsyncSession, data: dict) -> CategoryModel:
    item = CategoryModel(**data)
    db.add(item)
    await db.flush()
    return item


async def list_categories(
    db: AsyncSession,
    page: int,
    limit: int,
    search: str | None,
    active: bool | None,
    parent_id: UUID | None,
) -> tuple[int, list[CategoryModel]]:
    query = select(CategoryModel)
    count_query = select(func.count()).select_from(CategoryModel)
    filters = []
    if search:
        filters.append(or_(CategoryModel.name.ilike(f"%{search}%"), CategoryModel.slug.ilike(f"%{search}%")))
    if active is not None:
        filters.append(CategoryModel.active == active)
    if parent_id:
        filters.append(CategoryModel.parent_id == parent_id)
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)
    total = await db.scalar(count_query)
    result = await db.execute(
        query.order_by(CategoryModel.sort_order.asc(), CategoryModel.created_at.desc())
        .offset(_page_offset(page, limit))
        .limit(limit)
    )
    return total or 0, list(result.scalars().all())


async def get_category(db: AsyncSession, item_id: UUID) -> CategoryModel | None:
    return await db.get(CategoryModel, item_id)


async def delete_item(db: AsyncSession, item: object) -> None:
    await db.delete(item)

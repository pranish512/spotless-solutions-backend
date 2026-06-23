from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import UserStatusEnum
from app.repositories import admin_masters_repository as repo
from app.schemas.admin_masters import (
    BranchCreate,
    BranchRead,
    BranchUpdate,
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
    TagCreate,
    TagRead,
    TagUpdate,
    UserTypeCreate,
    UserTypeRead,
    UserTypeUpdate,
)


def _dump(schema, item) -> dict:
    return schema.model_validate(item).model_dump(mode="json")


def _apply_updates(item, values: dict) -> None:
    for key, value in values.items():
        setattr(item, key, value)


async def create_user_type(db: AsyncSession, payload: UserTypeCreate) -> dict:
    item = await repo.create_user_type(db, payload.model_dump())
    await db.commit()
    await db.refresh(item)
    return _dump(UserTypeRead, item)


async def list_user_types(db: AsyncSession, page: int, limit: int, search: str | None, status_filter: UserStatusEnum | None, kind: str | None) -> tuple[int, list[dict]]:
    total, rows = await repo.list_user_types(db, page, limit, search, status_filter, kind)
    return total, [_dump(UserTypeRead, row) for row in rows]


async def get_user_type(db: AsyncSession, item_id: UUID) -> dict:
    item = await repo.get_user_type(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User type not found")
    return _dump(UserTypeRead, item)


async def update_user_type(db: AsyncSession, item_id: UUID, payload: UserTypeUpdate) -> dict:
    item = await repo.get_user_type(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User type not found")
    _apply_updates(item, payload.model_dump(exclude_unset=True))
    await db.commit()
    await db.refresh(item)
    return _dump(UserTypeRead, item)


async def delete_user_type(db: AsyncSession, item_id: UUID) -> None:
    item = await repo.get_user_type(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User type not found")
    await repo.delete_item(db, item)
    await db.commit()


async def toggle_user_type(db: AsyncSession, item_id: UUID, active: bool) -> dict:
    status_value = UserStatusEnum.active if active else UserStatusEnum.inactive
    return await update_user_type(db, item_id, UserTypeUpdate(status=status_value))


async def create_branch(db: AsyncSession, payload: BranchCreate) -> dict:
    item = await repo.create_branch(db, payload.model_dump())
    await db.commit()
    await db.refresh(item)
    return _dump(BranchRead, item)


async def list_branches(db: AsyncSession, page: int, limit: int, search: str | None, status_filter: UserStatusEnum | None) -> tuple[int, list[dict]]:
    total, rows = await repo.list_branches(db, page, limit, search, status_filter)
    return total, [_dump(BranchRead, row) for row in rows]


async def get_branch(db: AsyncSession, item_id: UUID) -> dict:
    item = await repo.get_branch(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found")
    return _dump(BranchRead, item)


async def update_branch(db: AsyncSession, item_id: UUID, payload: BranchUpdate) -> dict:
    item = await repo.get_branch(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found")
    _apply_updates(item, payload.model_dump(exclude_unset=True))
    await db.commit()
    await db.refresh(item)
    return _dump(BranchRead, item)


async def delete_branch(db: AsyncSession, item_id: UUID) -> None:
    item = await repo.get_branch(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found")
    await repo.delete_item(db, item)
    await db.commit()


async def toggle_branch(db: AsyncSession, item_id: UUID, active: bool) -> dict:
    status_value = UserStatusEnum.active if active else UserStatusEnum.inactive
    return await update_branch(db, item_id, BranchUpdate(status=status_value))


NAVBAR_TAG_LIMIT = 3


async def _assert_navbar_capacity(db: AsyncSession, exclude_id: UUID | None = None) -> None:
    if await repo.count_navbar_tags(db, exclude_id=exclude_id) >= NAVBAR_TAG_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only {NAVBAR_TAG_LIMIT} tags can be shown in the navbar. Turn one off first.",
        )


async def create_tag(db: AsyncSession, payload: TagCreate) -> dict:
    data = payload.model_dump()
    if data.get("show_in_navbar"):
        await _assert_navbar_capacity(db)
    item = await repo.create_tag(db, data)
    await db.commit()
    await db.refresh(item)
    return _dump(TagRead, item)


async def list_tags(db: AsyncSession, page: int, limit: int, search: str | None, active: bool | None) -> tuple[int, list[dict]]:
    total, rows = await repo.list_tags(db, page, limit, search, active)
    return total, [_dump(TagRead, row) for row in rows]


async def get_tag(db: AsyncSession, item_id: UUID) -> dict:
    item = await repo.get_tag(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found")
    return _dump(TagRead, item)


async def update_tag(db: AsyncSession, item_id: UUID, payload: TagUpdate) -> dict:
    item = await repo.get_tag(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found")
    values = payload.model_dump(exclude_unset=True)
    if values.get("show_in_navbar") is True and not item.show_in_navbar:
        await _assert_navbar_capacity(db, exclude_id=item.id)
    _apply_updates(item, values)
    await db.commit()
    await db.refresh(item)
    return _dump(TagRead, item)


async def delete_tag(db: AsyncSession, item_id: UUID) -> None:
    item = await repo.get_tag(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found")
    await repo.delete_item(db, item)
    await db.commit()


async def toggle_tag(db: AsyncSession, item_id: UUID, active: bool) -> dict:
    return await update_tag(db, item_id, TagUpdate(active=active))


async def toggle_navbar(db: AsyncSession, item_id: UUID, show: bool) -> dict:
    return await update_tag(db, item_id, TagUpdate(show_in_navbar=show))


async def create_category(db: AsyncSession, payload: CategoryCreate) -> dict:
    item = await repo.create_category(db, payload.model_dump())
    await db.commit()
    await db.refresh(item)
    return _dump(CategoryRead, item)


async def list_categories(db: AsyncSession, page: int, limit: int, search: str | None, active: bool | None, parent_id: UUID | None) -> tuple[int, list[dict]]:
    total, rows = await repo.list_categories(db, page, limit, search, active, parent_id)
    return total, [_dump(CategoryRead, row) for row in rows]


async def get_category(db: AsyncSession, item_id: UUID) -> dict:
    item = await repo.get_category(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return _dump(CategoryRead, item)


async def update_category(db: AsyncSession, item_id: UUID, payload: CategoryUpdate) -> dict:
    item = await repo.get_category(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    _apply_updates(item, payload.model_dump(exclude_unset=True))
    await db.commit()
    await db.refresh(item)
    return _dump(CategoryRead, item)


async def delete_category(db: AsyncSession, item_id: UUID) -> None:
    item = await repo.get_category(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    await repo.delete_item(db, item)
    await db.commit()


async def toggle_category(db: AsyncSession, item_id: UUID, active: bool) -> dict:
    return await update_category(db, item_id, CategoryUpdate(active=active))

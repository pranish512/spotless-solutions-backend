from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.db.database import get_db
from app.models.models import AppScreenEnum, UserStatusEnum
from app.schemas.admin_masters import (
    BranchCreate,
    BranchUpdate,
    CategoryCreate,
    CategoryUpdate,
    TagCreate,
    TagUpdate,
    UserTypeCreate,
    UserTypeUpdate,
)
from app.services import admin_masters_service as service
from app.utils.responses import list_response, success_response
from app.utils.storage import IMAGE_EXTENSIONS, MAX_IMAGE_BYTES, get_public_url, save_upload

router = APIRouter(prefix="/admin")


@router.post(
    "/user-types",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(AppScreenEnum.user_types, "write"))],
)
async def create_user_type(payload: UserTypeCreate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.create_user_type(db, payload)
    return success_response("User type created successfully", data)


@router.get("/user-types", dependencies=[Depends(require_permission(AppScreenEnum.user_types, "read"))])
async def list_user_types(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: str | None = None,
    status_filter: UserStatusEnum | None = Query(default=None, alias="status"),
    kind: str | None = Query(default=None, pattern="^(customer|staff)$"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    total, items = await service.list_user_types(db, page, limit, search, status_filter, kind)
    return list_response("User types fetched successfully", total, page, limit, items)


@router.get("/user-types/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.user_types, "read"))])
async def get_user_type(item_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    return success_response("User type fetched successfully", await service.get_user_type(db, item_id))


@router.put("/user-types/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.user_types, "write"))])
async def update_user_type(item_id: UUID, payload: UserTypeUpdate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.update_user_type(db, item_id, payload)
    return success_response("User type updated successfully", data)


@router.patch("/user-types/{item_id}/status", dependencies=[Depends(require_permission(AppScreenEnum.user_types, "write"))])
async def toggle_user_type(item_id: UUID, active: bool, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.toggle_user_type(db, item_id, active)
    return success_response("User type status updated successfully", data)


@router.delete("/user-types/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.user_types, "delete"))])
async def delete_user_type(item_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    await service.delete_user_type(db, item_id)
    return success_response("User type deleted successfully")


@router.post(
    "/branches",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(AppScreenEnum.branches, "write"))],
)
async def create_branch(payload: BranchCreate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.create_branch(db, payload)
    return success_response("Branch created successfully", data)


@router.get("/branches", dependencies=[Depends(require_permission(AppScreenEnum.branches, "read"))])
async def list_branches(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: str | None = None,
    status_filter: UserStatusEnum | None = Query(default=None, alias="status"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    total, items = await service.list_branches(db, page, limit, search, status_filter)
    return list_response("Branches fetched successfully", total, page, limit, items)


@router.get("/branches/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.branches, "read"))])
async def get_branch(item_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    return success_response("Branch fetched successfully", await service.get_branch(db, item_id))


@router.put("/branches/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.branches, "write"))])
async def update_branch(item_id: UUID, payload: BranchUpdate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.update_branch(db, item_id, payload)
    return success_response("Branch updated successfully", data)


@router.patch("/branches/{item_id}/status", dependencies=[Depends(require_permission(AppScreenEnum.branches, "write"))])
async def toggle_branch(item_id: UUID, active: bool, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.toggle_branch(db, item_id, active)
    return success_response("Branch status updated successfully", data)


@router.delete("/branches/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.branches, "delete"))])
async def delete_branch(item_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    await service.delete_branch(db, item_id)
    return success_response("Branch deleted successfully")


@router.post(
    "/tags",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(AppScreenEnum.tags, "write"))],
)
async def create_tag(payload: TagCreate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.create_tag(db, payload)
    return success_response("Tag created successfully", data)


@router.get("/tags", dependencies=[Depends(require_permission(AppScreenEnum.tags, "read"))])
async def list_tags(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: str | None = None,
    active: bool | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    total, items = await service.list_tags(db, page, limit, search, active)
    return list_response("Tags fetched successfully", total, page, limit, items)


@router.get("/tags/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.tags, "read"))])
async def get_tag(item_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    return success_response("Tag fetched successfully", await service.get_tag(db, item_id))


@router.put("/tags/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.tags, "write"))])
async def update_tag(item_id: UUID, payload: TagUpdate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.update_tag(db, item_id, payload)
    return success_response("Tag updated successfully", data)


@router.patch("/tags/{item_id}/status", dependencies=[Depends(require_permission(AppScreenEnum.tags, "write"))])
async def toggle_tag(item_id: UUID, active: bool, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.toggle_tag(db, item_id, active)
    return success_response("Tag status updated successfully", data)


@router.patch("/tags/{item_id}/navbar", dependencies=[Depends(require_permission(AppScreenEnum.tags, "write"))])
async def toggle_tag_navbar(item_id: UUID, show: bool, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.toggle_navbar(db, item_id, show)
    return success_response("Tag navbar visibility updated successfully", data)


@router.delete("/tags/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.tags, "delete"))])
async def delete_tag(item_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    await service.delete_tag(db, item_id)
    return success_response("Tag deleted successfully")


@router.post(
    "/categories/upload-icon",
    dependencies=[Depends(require_permission(AppScreenEnum.categories, "write"))],
)
async def upload_category_icon(file: UploadFile = File(...)) -> dict:
    """Upload a category icon to object storage; returns its stored path + public URL."""
    rel_path, _ = await save_upload(file, "icons/categories", IMAGE_EXTENSIONS, MAX_IMAGE_BYTES)
    return success_response("Icon uploaded successfully", {"path": rel_path, "url": get_public_url(rel_path)})


@router.post(
    "/categories",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(AppScreenEnum.categories, "write"))],
)
async def create_category(payload: CategoryCreate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.create_category(db, payload)
    return success_response("Category created successfully", data)


@router.get("/categories", dependencies=[Depends(require_permission(AppScreenEnum.categories, "read"))])
async def list_categories(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: str | None = None,
    active: bool | None = None,
    parent_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    total, items = await service.list_categories(db, page, limit, search, active, parent_id)
    return list_response("Categories fetched successfully", total, page, limit, items)


@router.get("/categories/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.categories, "read"))])
async def get_category(item_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    return success_response("Category fetched successfully", await service.get_category(db, item_id))


@router.put("/categories/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.categories, "write"))])
async def update_category(item_id: UUID, payload: CategoryUpdate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.update_category(db, item_id, payload)
    return success_response("Category updated successfully", data)


@router.patch("/categories/{item_id}/status", dependencies=[Depends(require_permission(AppScreenEnum.categories, "write"))])
async def toggle_category(item_id: UUID, active: bool, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.toggle_category(db, item_id, active)
    return success_response("Category status updated successfully", data)


@router.delete("/categories/{item_id}", dependencies=[Depends(require_permission(AppScreenEnum.categories, "delete"))])
async def delete_category(item_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    await service.delete_category(db, item_id)
    return success_response("Category deleted successfully")

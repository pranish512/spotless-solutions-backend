from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.db.database import get_db
from app.models.models import AppScreenEnum
from app.services import policy_service
from app.utils.responses import list_response, success_response


router = APIRouter(prefix="/admin")


@router.get(
    "/policies",
    dependencies=[Depends(require_permission(AppScreenEnum.settings, "read"))],
)
async def list_policies(db: AsyncSession = Depends(get_db)) -> dict:
    items = await policy_service.list_policies(db)
    return list_response("Policies fetched successfully", len(items), 1, len(items), items)


@router.get(
    "/policies/{slug}",
    dependencies=[Depends(require_permission(AppScreenEnum.settings, "read"))],
)
async def get_policy(slug: str, db: AsyncSession = Depends(get_db)) -> dict:
    data = await policy_service.get_policy(db, slug)
    return success_response("Policy fetched successfully", data)


@router.put(
    "/policies/{slug}",
    dependencies=[Depends(require_permission(AppScreenEnum.settings, "write"))],
)
async def update_policy(
    slug: str,
    content: str | None = Form(None),
    title: str | None = Form(None),
    keep_images: str | None = Form(None),
    files: list[UploadFile] | None = File(None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    data = await policy_service.update_policy(
        db,
        slug=slug,
        content=content,
        title=title,
        keep_images=keep_images,
        files=files,
    )
    return success_response("Policy updated successfully", data)

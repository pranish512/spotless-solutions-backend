from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.database import get_db
from app.models.models import AppRoleEnum, AppScreenEnum
from app.services import policy_service
from app.utils.responses import list_response, success_response


router = APIRouter(prefix="/admin")

# Each admin policy page maps to its own screen enum so admins can grant edit
# rights on a single policy without unlocking every other content module.
POLICY_SLUG_SCREEN = {
    "cookies-policy": AppScreenEnum.cookies_policy,
    "about-us": AppScreenEnum.about_us,
    "order-cancellation-policy": AppScreenEnum.order_cancellation,
    "payment-and-security": AppScreenEnum.payment_security,
}


def _check_policy_permission(current_user, slug: str, action: str) -> None:
    """Raise 403 unless the caller can act on the given policy slug."""
    roles = {role.role.value for role in current_user.roles}
    if AppRoleEnum.admin.value in roles:
        return
    screen = POLICY_SLUG_SCREEN.get(slug)
    if not screen:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")
    permission = next(
        (item for item in current_user.screen_permissions if item.screen.value == screen.value),
        None,
    )
    if not permission or not getattr(permission, f"can_{action}", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Missing {screen.value}.{action} permission",
        )


@router.get("/policies")
async def list_policies(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    # Any staff with read access on at least one content page can see the list;
    # each returned entry is filtered client-side by the same per-policy screen.
    roles = {role.role.value for role in current_user.roles}
    if AppRoleEnum.admin.value not in roles:
        readable_screens = {
            item.screen.value
            for item in current_user.screen_permissions
            if item.can_read
        }
        allowed_screens = {s.value for s in POLICY_SLUG_SCREEN.values()}
        if readable_screens.isdisjoint(allowed_screens):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No policy read permission",
            )
    items = await policy_service.list_policies(db)
    return list_response("Policies fetched successfully", len(items), 1, len(items), items)


@router.get("/policies/{slug}")
async def get_policy(
    slug: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    _check_policy_permission(current_user, slug, "read")
    data = await policy_service.get_policy(db, slug)
    return success_response("Policy fetched successfully", data)


@router.put("/policies/{slug}")
async def update_policy(
    slug: str,
    content: str | None = Form(None),
    title: str | None = Form(None),
    keep_images: str | None = Form(None),
    files: list[UploadFile] | None = File(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    _check_policy_permission(current_user, slug, "write")
    data = await policy_service.update_policy(
        db,
        slug=slug,
        content=content,
        title=title,
        keep_images=keep_images,
        files=files,
    )
    return success_response("Policy updated successfully", data)

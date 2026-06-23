from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.db.database import get_db
from app.models.models import AppScreenEnum
from app.services import admin_services_service as service
from app.utils.responses import list_response, success_response


router = APIRouter(prefix="/admin")


@router.post(
    "/services",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(AppScreenEnum.services, "write"))],
)
async def create_service(
    name: str = Form(...),
    description: str | None = Form(None),
    status: str | None = Form("active"),
    sort_order: int = Form(0),
    image: UploadFile | None = File(None),
    brochure: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    data = await service.create_service(
        db,
        name=name,
        description=description,
        status_value=status,
        sort_order=sort_order,
        image=image,
        brochure=brochure,
    )
    return success_response("Service created successfully", data)


@router.get(
    "/services",
    dependencies=[Depends(require_permission(AppScreenEnum.services, "read"))],
)
async def list_services(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: str | None = None,
    active: bool | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await service.list_services(
        db,
        page=page,
        limit=limit,
        search=search,
        active_only=bool(active) if active is not None else False,
    )
    return list_response(
        "Services fetched successfully",
        result["total"],
        result["page"],
        result["limit"],
        result["items"],
    )


@router.get(
    "/services/{service_id}",
    dependencies=[Depends(require_permission(AppScreenEnum.services, "read"))],
)
async def get_service(service_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.get_service(db, service_id)
    return success_response("Service fetched successfully", data)


@router.put(
    "/services/{service_id}",
    dependencies=[Depends(require_permission(AppScreenEnum.services, "write"))],
)
async def update_service(
    service_id: UUID,
    name: str | None = Form(None),
    description: str | None = Form(None),
    status: str | None = Form(None),
    sort_order: int | None = Form(None),
    clear_brochure: bool = Form(False),
    image: UploadFile | None = File(None),
    brochure: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    data = await service.update_service(
        db,
        service_id=service_id,
        name=name,
        description=description,
        status_value=status,
        sort_order=sort_order,
        image=image,
        brochure=brochure,
        clear_brochure=clear_brochure,
    )
    return success_response("Service updated successfully", data)


@router.patch(
    "/services/{service_id}/status",
    dependencies=[Depends(require_permission(AppScreenEnum.services, "write"))],
)
async def toggle_service_status(
    service_id: UUID,
    active: bool = Query(...),
    db: AsyncSession = Depends(get_db),
) -> dict:
    data = await service.toggle_status(db, service_id, active)
    return success_response("Service status updated successfully", data)


@router.delete(
    "/services/{service_id}",
    dependencies=[Depends(require_permission(AppScreenEnum.services, "delete"))],
)
async def delete_service(service_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    await service.delete_service(db, service_id)
    return success_response("Service deleted successfully")

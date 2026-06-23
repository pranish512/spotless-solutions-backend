from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.database import get_db
from app.schemas.address import AddressCreate, AddressUpdate
from app.services import address_service
from app.utils.responses import list_response, success_response


router = APIRouter(prefix="/user/addresses", tags=["addresses"])


@router.get("")
async def list_addresses(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    result = await address_service.list_addresses(
        db, current_user.id, page=page, limit=limit
    )
    return list_response(
        "Addresses fetched successfully",
        result["total"],
        result["page"],
        result["limit"],
        result["items"],
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_address(
    payload: AddressCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await address_service.create_address(db, current_user.id, payload.model_dump())
    return success_response("Address created successfully", data)


@router.get("/{address_id}")
async def get_address(
    address_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await address_service.get_address(db, current_user.id, address_id)
    return success_response("Address fetched successfully", data)


@router.put("/{address_id}")
async def update_address(
    address_id: UUID,
    payload: AddressUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await address_service.update_address(
        db, current_user.id, address_id, payload.model_dump(exclude_unset=True)
    )
    return success_response("Address updated successfully", data)


@router.patch("/{address_id}/default")
async def set_default_address(
    address_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    data = await address_service.set_default_address(db, current_user.id, address_id)
    return success_response("Default address updated", data)


@router.delete("/{address_id}")
async def delete_address(
    address_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    await address_service.delete_address(db, current_user.id, address_id)
    return success_response("Address deleted successfully")

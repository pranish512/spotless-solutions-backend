from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.db.database import get_db
from app.models.models import AppScreenEnum
from app.schemas.offer import OfferCreate, OfferUpdate
from app.services import offer_service
from app.utils.responses import list_response, success_response


# Admin endpoints — managed under the Settings screen RBAC.
admin_router = APIRouter(prefix="/admin/offers", tags=["admin offers"])


@admin_router.get(
    "",
    dependencies=[Depends(require_permission(AppScreenEnum.offers, "read"))],
)
async def list_admin_offers(db: AsyncSession = Depends(get_db)) -> dict:
    items = await offer_service.list_offers(db, enabled_only=False)
    return list_response("Offers fetched successfully", len(items), 1, len(items) or 1, items)


@admin_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(AppScreenEnum.offers, "write"))],
)
async def create_offer(
    payload: OfferCreate, db: AsyncSession = Depends(get_db)
) -> dict:
    data = await offer_service.create_offer(db, payload.model_dump())
    return success_response("Offer created successfully", data)


@admin_router.put(
    "/{offer_id}",
    dependencies=[Depends(require_permission(AppScreenEnum.offers, "write"))],
)
async def update_offer(
    offer_id: UUID, payload: OfferUpdate, db: AsyncSession = Depends(get_db)
) -> dict:
    data = await offer_service.update_offer(
        db, offer_id, payload.model_dump(exclude_unset=True)
    )
    return success_response("Offer updated successfully", data)


@admin_router.patch(
    "/{offer_id}/toggle",
    dependencies=[Depends(require_permission(AppScreenEnum.offers, "write"))],
)
async def toggle_offer(offer_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    data = await offer_service.toggle_offer(db, offer_id)
    return success_response("Offer status updated", data)


@admin_router.delete(
    "/{offer_id}",
    dependencies=[Depends(require_permission(AppScreenEnum.offers, "delete"))],
)
async def delete_offer(offer_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    await offer_service.delete_offer(db, offer_id)
    return success_response("Offer deleted successfully")


# Public endpoint — what the customer header reads.
public_router = APIRouter(tags=["public offers"])


@public_router.get("/offers")
async def list_public_offers(db: AsyncSession = Depends(get_db)) -> dict:
    items = await offer_service.list_offers(db, enabled_only=True)
    return list_response("Offers fetched successfully", len(items), 1, len(items) or 1, items)

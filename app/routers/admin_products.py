from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.db.database import get_db
from app.models.models import AppScreenEnum, ProductTypeEnum
from app.schemas.admin_products import ProductCreate, ProductUpdate
from app.services import admin_products_service as service
from app.utils.responses import list_response, success_response

router = APIRouter(prefix="/admin")


@router.post(
    "/products",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(AppScreenEnum.products, "write"))],
)
async def create_product(payload: ProductCreate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.create_product(db, payload)
    return success_response("Product created successfully", data)


@router.get("/products", dependencies=[Depends(require_permission(AppScreenEnum.products, "read"))])
async def list_products(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: str | None = None,
    active: bool | None = None,
    category_id: UUID | None = None,
    product_type: ProductTypeEnum | None = None,
    tag_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    total, items = await service.list_products(db, page, limit, search, active, category_id, product_type, tag_id)
    return list_response("Products fetched successfully", total, page, limit, items)


@router.get("/products/{product_id}", dependencies=[Depends(require_permission(AppScreenEnum.products, "read"))])
async def get_product(product_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    return success_response("Product fetched successfully", await service.get_product(db, product_id))


@router.put("/products/{product_id}", dependencies=[Depends(require_permission(AppScreenEnum.products, "write"))])
async def update_product(product_id: UUID, payload: ProductUpdate, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.update_product(db, product_id, payload)
    return success_response("Product updated successfully", data)


@router.patch("/products/{product_id}/status", dependencies=[Depends(require_permission(AppScreenEnum.products, "write"))])
async def toggle_product(product_id: UUID, active: bool, db: AsyncSession = Depends(get_db)) -> dict:
    data = await service.toggle_product(db, product_id, active)
    return success_response("Product status updated successfully", data)


@router.delete("/products/{product_id}", dependencies=[Depends(require_permission(AppScreenEnum.products, "delete"))])
async def delete_product(product_id: UUID, db: AsyncSession = Depends(get_db)) -> dict:
    await service.delete_product(db, product_id)
    return success_response("Product deleted successfully")

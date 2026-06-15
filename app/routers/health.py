from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.services.health_service import check_database, get_health
from app.utils.responses import success_response

#project:
from app.core.logger import logger

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    return success_response("API is healthy", get_health())


@router.get("/health/db")
async def database_health_check(db: AsyncSession = Depends(get_db)) -> dict:
    data = await check_database(db)
    logger.info(f"Health API triggered and Database connection is healthy - {data}")
    return success_response("Database connection is healthy", data)

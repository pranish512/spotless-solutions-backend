from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_config
from app.core.logger import logger
from app.db.database import get_db
from app.services import seed_service
from app.utils.responses import success_response


router = APIRouter(prefix="/dev", tags=["dev"])

ALLOWED_ENVS = {"development", "dev", "local", "test"}


def _check_dev_environment() -> None:
    config = get_config()
    if config.app_env.lower() not in ALLOWED_ENVS:
        logger.error("Dev endpoint blocked - app_env=%s", config.app_env)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Dev endpoints are disabled in this environment",
        )


@router.post("/seed-users")
async def seed_users(db: AsyncSession = Depends(get_db)) -> dict:
    """Bootstrap branches, user types, and 6 default test users (admin / staff / customer).

    Idempotent: re-running is safe. Existing users are returned with `created: false`.
    Only enabled when APP_ENV is one of: development, dev, local, test.
    """
    _check_dev_environment()
    logger.info("Seed users triggered")
    data = await seed_service.seed_users(db)
    created_count = sum(1 for u in data["users"] if u["created"])
    existed_count = len(data["users"]) - created_count
    logger.info(
        "Seed completed - %d users created, %d already existed",
        created_count,
        existed_count,
    )
    return success_response(
        f"Seed ready: {created_count} users created, {existed_count} already existed. "
        "Use the credentials in `data.users` to log in.",
        data,
    )

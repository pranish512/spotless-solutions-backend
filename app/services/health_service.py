from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.health_repository import ping_database


def get_health() -> dict[str, str]:
    return {"status": "ok"}


async def check_database(db: AsyncSession) -> dict[str, str]:
    await ping_database(db)
    return {"database": "ok"}

import asyncio

from app.db.base import Base
from app.db.database import engine
from app import models  # noqa: F401


async def init_db() -> None:
    """Create database tables for local development."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)


if __name__ == "__main__":
    asyncio.run(init_db())

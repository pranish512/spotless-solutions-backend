from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import PolicyModel


async def list_all(db: AsyncSession) -> list[PolicyModel]:
    result = await db.execute(select(PolicyModel).order_by(PolicyModel.title.asc()))
    return list(result.scalars().all())


async def get_by_slug(db: AsyncSession, slug: str) -> PolicyModel | None:
    result = await db.execute(select(PolicyModel).where(PolicyModel.slug == slug))
    return result.scalar_one_or_none()


async def create(db: AsyncSession, data: dict) -> PolicyModel:
    policy = PolicyModel(**data)
    db.add(policy)
    await db.flush()
    return policy


async def update(db: AsyncSession, policy: PolicyModel, data: dict) -> PolicyModel:
    for key, value in data.items():
        setattr(policy, key, value)
    await db.flush()
    return policy

from fastapi import APIRouter

from app.schemas.service import ServiceRead

router = APIRouter()


@router.get("", response_model=list[ServiceRead])
async def list_services() -> list[ServiceRead]:
    # Placeholder data keeps the frontend integration contract visible early.
    return [
        ServiceRead(id=1, name="Residential Cleaning", description="Home cleaning services"),
        ServiceRead(id=2, name="Commercial Cleaning", description="Office and workspace cleaning"),
    ]

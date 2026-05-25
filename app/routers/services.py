from fastapi import APIRouter

from app.services.services_service import list_sample_services
from app.utils.responses import success_response

router = APIRouter()


@router.get("")
async def list_services() -> dict:
    return success_response("Services fetched successfully", list_sample_services())

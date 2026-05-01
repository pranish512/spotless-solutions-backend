from fastapi import APIRouter

from app.api.v1.endpoints import health, orders, services

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(orders.router, prefix="/orders", tags=["orders"])
api_router.include_router(services.router, prefix="/services", tags=["services"])

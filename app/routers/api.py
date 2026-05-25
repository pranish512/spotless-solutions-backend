from fastapi import APIRouter

from app.routers import admin_masters, admin_products, admin_users, auth, health, services

api_router = APIRouter(prefix="/api")
api_router.include_router(auth.router)
api_router.include_router(admin_masters.router, tags=["admin masters"])
api_router.include_router(admin_users.router, tags=["admin users"])
api_router.include_router(admin_products.router, tags=["admin products"])
api_router.include_router(health.router, tags=["health"])
api_router.include_router(services.router, prefix="/services", tags=["services"])

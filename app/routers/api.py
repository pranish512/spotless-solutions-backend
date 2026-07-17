from fastapi import APIRouter

from app.routers import (
    addresses,
    admin_dashboard,
    admin_masters,
    admin_orders,
    admin_policies,
    admin_products,
    admin_services,
    admin_uploads,
    admin_users,
    auth,
    cart,
    customer_orders,
    dev,
    health,
    payments,
    offers,
    policies_public,
    products_public,
    reach_us,
    reviews,
    search,
    services,
    wishlist,
)

api_router = APIRouter(prefix="/api")
api_router.include_router(auth.router)
api_router.include_router(admin_masters.router, tags=["admin masters"])
api_router.include_router(admin_users.router, tags=["admin users"])
api_router.include_router(admin_products.router, tags=["admin products"])
api_router.include_router(admin_services.router, tags=["admin services"])
api_router.include_router(admin_uploads.router, tags=["admin uploads"])
api_router.include_router(admin_policies.router, tags=["admin policies"])
api_router.include_router(admin_orders.router)
api_router.include_router(admin_dashboard.router, tags=["admin dashboard"])
api_router.include_router(payments.router)
api_router.include_router(cart.router)
api_router.include_router(addresses.router)
api_router.include_router(wishlist.router)
api_router.include_router(customer_orders.router)
api_router.include_router(reviews.customer_router)
api_router.include_router(reviews.public_router)
api_router.include_router(reviews.admin_router)
api_router.include_router(products_public.router)
api_router.include_router(search.router)
api_router.include_router(policies_public.router)
api_router.include_router(reach_us.admin_router)
api_router.include_router(reach_us.public_router)
api_router.include_router(offers.admin_router)
api_router.include_router(offers.public_router)
api_router.include_router(health.router, tags=["health"])
api_router.include_router(services.router, prefix="/services", tags=["services"])
api_router.include_router(dev.router)

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import hash_password
from app.models.models import (
    AppRoleEnum,
    AppScreenEnum,
    BranchModel,
    CategoryModel,
    ProductModel,
    ProductTagModel,
    ProductTypeEnum,
    ProfileModel,
    ServiceModel,
    TagModel,
    UserRoleModel,
    UserScreenPermissionModel,
    UserStatusEnum,
    UserTypeModel,
)


SEED_BRANCHES = [
    {"name": "Main Branch", "description": "Primary office and dispatch location"},
    {"name": "Warehouse", "description": "Inventory storage facility"},
]

SEED_USER_TYPES = [
    {"name": "Customer", "kind": "customer", "description": "End consumer"},
    {"name": "Store Manager", "kind": "staff", "description": "Manages product catalog, categories, and tags"},
    {"name": "Order Manager", "kind": "staff", "description": "Handles orders, dispatches, and reports"},
    {"name": "User Administrator", "kind": "staff", "description": "Manages users, staff, branches, user types"},
]

# Screen-level RBAC templates per staff user-type.
# Tuple format: (screen, can_read, can_write, can_delete)
STAFF_PERMISSIONS = {
    "Store Manager": [
        (AppScreenEnum.dashboard, True, False, False),
        (AppScreenEnum.products, True, True, True),
        (AppScreenEnum.categories, True, True, True),
        (AppScreenEnum.tags, True, True, True),
        (AppScreenEnum.services, True, True, True),
    ],
    "Order Manager": [
        (AppScreenEnum.dashboard, True, False, False),
        (AppScreenEnum.orders, True, True, False),
        (AppScreenEnum.reports, True, False, False),
    ],
    "User Administrator": [
        (AppScreenEnum.dashboard, True, False, False),
        (AppScreenEnum.users, True, True, True),
        (AppScreenEnum.staff, True, True, True),
        (AppScreenEnum.user_types, True, True, False),
        (AppScreenEnum.branches, True, True, False),
    ],
}

SEED_CATEGORIES = [
    {"name": "Cleaning Liquids", "slug": "cleaning-liquids", "sort_order": 1},
    {"name": "Gloves", "slug": "gloves", "sort_order": 2},
    {"name": "Masks & Safety", "slug": "masks-safety", "sort_order": 3},
    {"name": "Car Cleaning", "slug": "car-cleaning", "sort_order": 4},
    {"name": "Cleaning Tools", "slug": "cleaning-tools", "sort_order": 5},
    {"name": "Kitchen Care", "slug": "kitchen-care", "sort_order": 6},
]

SEED_TAGS = [
    {"name": "Best Seller", "color": "#f59e0b"},
    {"name": "New Arrival", "color": "#10b981"},
    {"name": "On Sale", "color": "#ef4444"},
    {"name": "Eco-Friendly", "color": "#22c55e"},
]

SEED_PRODUCTS = [
    {
        "name": "Premium Multi-Surface Cleaner Spray 500ml",
        "slug": "premium-multi-surface-cleaner-spray-500ml",
        "description": (
            "A pH-balanced formula that cuts through grease, grime, and everyday stains "
            "without leaving streaks. Safe on glass, ceramic, marble, stainless steel, "
            "and laminated wood. Comes in an ergonomic spray bottle for one-handed use."
        ),
        "highlights": [
            "Streak-free shine on multiple surfaces",
            "Disinfectant action against 99.9% bacteria",
            "Lemon-fresh fragrance with long-lasting freshness",
            "Eco-friendly bio-degradable formula",
        ],
        "category": "Cleaning Liquids",
        "tags": ["Best Seller", "Eco-Friendly"],
        "image": "https://images.unsplash.com/photo-1585421514738-01798e348b17?auto=format&fit=crop&w=900&q=80",
        "actual_price": 499,
        "selling_price": 249,
        "discount_percent": 50,
        "quantity_available": 120,
        "manufacturer": "Spotless Care",
        "avg_rating": 4.5,
        "rating_count": 312,
    },
    {
        "name": "Heavy Duty Rubber Gloves — Reusable Pair",
        "slug": "heavy-duty-rubber-gloves-reusable-pair",
        "description": (
            "Thick textured rubber gloves with a soft cotton lining keep hands dry and "
            "protected during long cleaning sessions. Extended cuff prevents water seepage. "
            "Suitable for kitchen, bathroom, and gardening tasks."
        ),
        "highlights": [
            "Textured grip prevents slips",
            "Cotton flock lining for all-day comfort",
            "Extended cuff blocks water entry",
            "Reusable and easy to clean",
        ],
        "category": "Gloves",
        "tags": ["Best Seller"],
        "image": "https://images.unsplash.com/photo-1583946099390-83bdb18cb91f?auto=format&fit=crop&w=900&q=80",
        "actual_price": 299,
        "selling_price": 149,
        "discount_percent": 50,
        "quantity_available": 250,
        "manufacturer": "Spotless Care",
        "avg_rating": 4.2,
        "rating_count": 187,
    },
    {
        "name": "N95 Protective Mask — Pack of 10",
        "slug": "n95-protective-mask-pack-of-10",
        "description": (
            "Five-layer N95 respirator masks engineered to filter 95% of airborne "
            "particulates. Adjustable nose clip and soft ear loops for an all-day "
            "comfortable fit. Individually packed for hygienic storage."
        ),
        "highlights": [
            "5-layer protective filter",
            "Adjustable nose clip for snug fit",
            "Soft ear loops, no irritation",
            "Individually packed for hygiene",
        ],
        "category": "Masks & Safety",
        "tags": ["New Arrival"],
        "image": "https://images.unsplash.com/photo-1584634731339-252c581abfc5?auto=format&fit=crop&w=900&q=80",
        "actual_price": 599,
        "selling_price": 399,
        "discount_percent": 33,
        "quantity_available": 80,
        "manufacturer": "SafeBreathe",
        "avg_rating": 4.8,
        "rating_count": 456,
    },
    {
        "name": "Complete Car Cleaning Kit — 8 Piece Set",
        "slug": "complete-car-cleaning-kit-8-piece-set",
        "description": (
            "Everything you need to keep your car spotless inside and out: microfibre "
            "wash mitt, drying towel, glass cleaner, dashboard polish, tyre dressing, "
            "wheel brush, and detail brushes. Comes in a sturdy carry bag."
        ),
        "highlights": [
            "8 carefully chosen detailing essentials",
            "Streak-free interior and exterior finish",
            "Compact carry bag for easy storage",
            "Suitable for all paint colours",
        ],
        "category": "Car Cleaning",
        "tags": ["On Sale"],
        "image": "https://images.unsplash.com/photo-1605618826115-fb9e775cfe55?auto=format&fit=crop&w=900&q=80",
        "actual_price": 1499,
        "selling_price": 899,
        "discount_percent": 40,
        "quantity_available": 45,
        "manufacturer": "AutoShine",
        "avg_rating": 4.6,
        "rating_count": 98,
    },
    {
        "name": "Microfiber Mop with Extendable Handle",
        "slug": "microfiber-mop-with-extendable-handle",
        "description": (
            "Lightweight aluminium handle extends to 1.6 m, with a 360° rotating head "
            "that fits under low furniture. The reusable microfibre pad lifts dust, "
            "spills, and pet hair without scratching delicate floors."
        ),
        "highlights": [
            "360° rotating head reaches every corner",
            "Reusable, machine-washable microfibre pad",
            "Adjustable from 1.0 m to 1.6 m",
            "Suitable for tiles, wood, and laminate",
        ],
        "category": "Cleaning Tools",
        "tags": ["Best Seller"],
        "image": "https://images.unsplash.com/photo-1581578017093-cd30fce4eeb7?auto=format&fit=crop&w=900&q=80",
        "actual_price": 999,
        "selling_price": 599,
        "discount_percent": 40,
        "quantity_available": 65,
        "manufacturer": "Spotless Care",
        "avg_rating": 4.0,
        "rating_count": 142,
    },
    {
        "name": "Kitchen Degreaser Spray — Lemon Fresh 750ml",
        "slug": "kitchen-degreaser-spray-lemon-fresh-750ml",
        "description": (
            "Cuts through baked-on grease on stove tops, chimneys, and tiles without "
            "harsh fumes. Lemon-fresh fragrance neutralises kitchen odours for a clean "
            "every cook deserves."
        ),
        "highlights": [
            "Removes baked-on grease in one wipe",
            "Lemon-fresh fragrance",
            "Safe on stainless steel and tiles",
            "No harsh ammonia fumes",
        ],
        "category": "Kitchen Care",
        "tags": ["New Arrival", "Eco-Friendly"],
        "image": "https://images.unsplash.com/photo-1532601224476-15c79f2f7a51?auto=format&fit=crop&w=900&q=80",
        "actual_price": 349,
        "selling_price": 199,
        "discount_percent": 43,
        "quantity_available": 110,
        "manufacturer": "Spotless Care",
        "avg_rating": 4.3,
        "rating_count": 76,
    },
]


SEED_SERVICES = [
    {
        "name": "Integrated Hygiene Solutions",
        "description": (
            "End-to-end campus maintenance combining trained manpower, modern equipment "
            "and a structured pre-work schedule to keep your facility spotless, safe and "
            "audit-ready every day."
        ),
        "image_path": "https://images.unsplash.com/photo-1581578731548-c64695cc6952?auto=format&fit=crop&w=1200&q=80",
        "sort_order": 1,
    },
    {
        "name": "Manpower Cleaning Services",
        "description": (
            "Skilled, unskilled and production-support manpower trained in hygiene "
            "protocols, safety standards and customer etiquette — delivered at the scale "
            "your operation needs."
        ),
        "image_path": "https://images.unsplash.com/photo-1584820927498-cfe5211fd8bf?auto=format&fit=crop&w=1200&q=80",
        "sort_order": 2,
    },
    {
        "name": "Deep Cleaning Services",
        "description": (
            "Periodic deep cleaning of floors, restrooms, glass facades and high-touch "
            "areas using hospital-grade chemicals and certified equipment for a visibly "
            "transformed environment."
        ),
        "image_path": "https://images.unsplash.com/photo-1527515637462-cff94eecc1ac?auto=format&fit=crop&w=1200&q=80",
        "sort_order": 3,
    },
]


SEED_USERS = [
    {
        "name": "Admin User",
        "email": "admin@spotless.com",
        "password": "Admin@123",
        "role": AppRoleEnum.admin,
        "branch": "Main Branch",
        "user_type": None,
        "responsibilities": "System administrator with full access",
    },
    {
        "name": "Sarah Catalog",
        "email": "staff.products@spotless.com",
        "password": "Staff@123",
        "role": AppRoleEnum.staff,
        "branch": "Main Branch",
        "user_type": "Store Manager",
        "responsibilities": "Product catalog management",
    },
    {
        "name": "Ravi Dispatch",
        "email": "staff.orders@spotless.com",
        "password": "Staff@123",
        "role": AppRoleEnum.staff,
        "branch": "Warehouse",
        "user_type": "Order Manager",
        "responsibilities": "Order processing and shipment tracking",
    },
    {
        "name": "Priya Admin",
        "email": "staff.users@spotless.com",
        "password": "Staff@123",
        "role": AppRoleEnum.staff,
        "branch": "Main Branch",
        "user_type": "User Administrator",
        "responsibilities": "User and staff lifecycle management",
    },
    {
        "name": "John Customer",
        "email": "customer1@spotless.com",
        "password": "Customer@123",
        "role": AppRoleEnum.customer,
        "branch": None,
        "user_type": "Customer",
        "responsibilities": None,
    },
    {
        "name": "Asha Customer",
        "email": "customer2@spotless.com",
        "password": "Customer@123",
        "role": AppRoleEnum.customer,
        "branch": None,
        "user_type": "Customer",
        "responsibilities": None,
    },
]


async def _ensure_branch(db: AsyncSession, name: str, description: str) -> tuple[BranchModel, bool]:
    result = await db.execute(select(BranchModel).where(BranchModel.name == name))
    branch = result.scalar_one_or_none()
    if branch:
        return branch, False
    branch = BranchModel(name=name, description=description, status=UserStatusEnum.active)
    db.add(branch)
    await db.flush()
    return branch, True


async def _ensure_user_type(
    db: AsyncSession, name: str, kind: str, description: str
) -> tuple[UserTypeModel, bool]:
    result = await db.execute(select(UserTypeModel).where(UserTypeModel.name == name))
    user_type = result.scalar_one_or_none()
    if user_type:
        return user_type, False
    user_type = UserTypeModel(
        name=name, kind=kind, description=description, status=UserStatusEnum.active
    )
    db.add(user_type)
    await db.flush()
    return user_type, True


async def _ensure_user(
    db: AsyncSession,
    *,
    name: str,
    email: str,
    password: str,
    role: AppRoleEnum,
    branch_id,
    user_type_id,
    responsibilities,
    screen_permissions,
) -> tuple[ProfileModel, bool]:
    result = await db.execute(
        select(ProfileModel).where(func.lower(ProfileModel.email) == email.lower())
    )
    user = result.scalar_one_or_none()
    if user:
        return user, False
    user = ProfileModel(
        id=uuid.uuid4(),
        name=name,
        email=email,
        password_hash=hash_password(password),
        user_type_id=user_type_id,
        branch_id=branch_id,
        responsibilities=responsibilities,
        status=UserStatusEnum.active,
    )
    db.add(user)
    await db.flush()
    db.add(UserRoleModel(user_id=user.id, role=role))
    for screen, can_read, can_write, can_delete in screen_permissions:
        db.add(
            UserScreenPermissionModel(
                user_id=user.id,
                screen=screen,
                can_read=can_read,
                can_write=can_write,
                can_delete=can_delete,
            )
        )
    await db.flush()
    return user, True


def _screens_summary(role: AppRoleEnum, permissions) -> str:
    if role == AppRoleEnum.admin:
        return "all screens (admin role bypasses screen permissions)"
    if role == AppRoleEnum.customer:
        return "customer-facing routes only (no admin screens)"
    if not permissions:
        return "no screen permissions"
    parts = []
    for screen, can_read, can_write, can_delete in permissions:
        flags = []
        if can_read:
            flags.append("R")
        if can_write:
            flags.append("W")
        if can_delete:
            flags.append("D")
        parts.append(f"{screen.value}({'/'.join(flags)})")
    return ", ".join(parts)


_slug_re = __import__("re").compile(r"[^a-z0-9]+")


def _slugify(value: str) -> str:
    return _slug_re.sub("-", value.lower()).strip("-")


async def _ensure_category(db: AsyncSession, spec: dict) -> tuple[CategoryModel, bool]:
    result = await db.execute(select(CategoryModel).where(CategoryModel.slug == spec["slug"]))
    existing = result.scalar_one_or_none()
    if existing:
        return existing, False
    category = CategoryModel(
        name=spec["name"],
        slug=spec["slug"],
        sort_order=spec.get("sort_order", 0),
        active=True,
    )
    db.add(category)
    await db.flush()
    return category, True


async def _ensure_tag(db: AsyncSession, spec: dict) -> tuple[TagModel, bool]:
    result = await db.execute(select(TagModel).where(TagModel.name == spec["name"]))
    existing = result.scalar_one_or_none()
    if existing:
        return existing, False
    tag = TagModel(name=spec["name"], color=spec.get("color"), active=True)
    db.add(tag)
    await db.flush()
    return tag, True


async def _ensure_product(
    db: AsyncSession, spec: dict, category_map: dict, tag_map: dict
) -> tuple[ProductModel, bool]:
    result = await db.execute(select(ProductModel).where(ProductModel.slug == spec["slug"]))
    existing = result.scalar_one_or_none()
    if existing:
        return existing, False
    category = category_map.get(spec.get("category"))
    product = ProductModel(
        name=spec["name"],
        slug=spec["slug"],
        description=spec["description"],
        highlights=list(spec.get("highlights", [])),
        category_id=category.id if category else None,
        product_type=ProductTypeEnum.simple,
        image=spec.get("image"),
        actual_price=spec["actual_price"],
        selling_price=spec["selling_price"],
        discount_percent=spec.get("discount_percent", 0),
        quantity_available=spec.get("quantity_available", 0),
        manufacturer=spec.get("manufacturer"),
        avg_rating=spec.get("avg_rating", 0),
        rating_count=spec.get("rating_count", 0),
        enable_rating=True,
        show_rating=True,
        active=True,
    )
    db.add(product)
    await db.flush()
    for tag_name in spec.get("tags", []):
        tag = tag_map.get(tag_name)
        if tag:
            db.add(ProductTagModel(product_id=product.id, tag_id=tag.id))
    await db.flush()
    return product, True


async def _ensure_service(
    db: AsyncSession,
    *,
    name: str,
    description: str,
    image_path: str | None,
    sort_order: int,
) -> tuple[ServiceModel, bool]:
    result = await db.execute(select(ServiceModel).where(ServiceModel.name == name))
    existing = result.scalar_one_or_none()
    if existing:
        return existing, False
    service = ServiceModel(
        name=name,
        slug=_slugify(name),
        description=description,
        image_path=image_path,
        status=UserStatusEnum.active,
        sort_order=sort_order,
    )
    db.add(service)
    await db.flush()
    return service, True


async def seed_users(db: AsyncSession) -> dict:
    """Idempotent seed of branches, user types, services and the 6 default test users."""
    branches_out = []
    branch_map: dict[str, BranchModel] = {}
    for spec in SEED_BRANCHES:
        branch, created = await _ensure_branch(db, spec["name"], spec["description"])
        branch_map[branch.name] = branch
        branches_out.append({"id": str(branch.id), "name": branch.name, "created": created})

    user_types_out = []
    user_type_map: dict[str, UserTypeModel] = {}
    for spec in SEED_USER_TYPES:
        user_type, created = await _ensure_user_type(
            db, spec["name"], spec["kind"], spec["description"]
        )
        user_type_map[user_type.name] = user_type
        user_types_out.append(
            {
                "id": str(user_type.id),
                "name": user_type.name,
                "kind": user_type.kind,
                "created": created,
            }
        )

    users_out = []
    for spec in SEED_USERS:
        branch = branch_map.get(spec["branch"]) if spec["branch"] else None
        user_type = user_type_map.get(spec["user_type"]) if spec["user_type"] else None
        permissions = (
            STAFF_PERMISSIONS.get(spec["user_type"], [])
            if spec["role"] == AppRoleEnum.staff
            else []
        )

        user, created = await _ensure_user(
            db,
            name=spec["name"],
            email=spec["email"],
            password=spec["password"],
            role=spec["role"],
            branch_id=branch.id if branch else None,
            user_type_id=user_type.id if user_type else None,
            responsibilities=spec["responsibilities"],
            screen_permissions=permissions,
        )

        users_out.append(
            {
                "id": str(user.id),
                "name": user.name,
                "email": user.email,
                "password": spec["password"],
                "role": spec["role"].value,
                "branch": branch.name if branch else None,
                "user_type": user_type.name if user_type else None,
                "screens": _screens_summary(spec["role"], permissions),
                "created": created,
            }
        )

    categories_out = []
    category_map: dict[str, CategoryModel] = {}
    for spec in SEED_CATEGORIES:
        category, created = await _ensure_category(db, spec)
        category_map[category.name] = category
        categories_out.append({"id": str(category.id), "name": category.name, "created": created})

    tags_out = []
    tag_map: dict[str, TagModel] = {}
    for spec in SEED_TAGS:
        tag, created = await _ensure_tag(db, spec)
        tag_map[tag.name] = tag
        tags_out.append({"id": str(tag.id), "name": tag.name, "created": created})

    products_out = []
    for spec in SEED_PRODUCTS:
        product, created = await _ensure_product(db, spec, category_map, tag_map)
        products_out.append(
            {"id": str(product.id), "name": product.name, "slug": product.slug, "created": created}
        )

    services_out = []
    for spec in SEED_SERVICES:
        svc, created = await _ensure_service(
            db,
            name=spec["name"],
            description=spec["description"],
            image_path=spec["image_path"],
            sort_order=spec["sort_order"],
        )
        services_out.append(
            {
                "id": str(svc.id),
                "name": svc.name,
                "slug": svc.slug,
                "created": created,
            }
        )

    await db.commit()

    return {
        "branches": branches_out,
        "user_types": user_types_out,
        "categories": categories_out,
        "tags": tags_out,
        "products": products_out,
        "services": services_out,
        "users": users_out,
    }

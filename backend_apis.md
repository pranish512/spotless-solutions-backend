# Spotless Solutions Backend APIs

Base URL: `http://localhost:8000`

Common headers:

```http
Content-Type: application/json
Authorization: Bearer <token>
```

Response formats:

```json
{"success": true, "message": "Created successfully", "data": {}}
```

```json
{"success": true, "message": "Fetched successfully", "total": 100, "page": 1, "limit": 10, "items": []}
```

```json
{"success": false, "message": "Validation failed"}
```

> Auth Required is marked `Yes` for admin APIs. JWT/RBAC enforcement will be wired when the auth module is implemented.

## Masters - User Type

| API Title | Endpoint Path | Method | Description | Auth Required | Query Params | Path Variables |
|---|---|---|---|---|---|---|
| Create User Type | `/api/admin/user-types` | POST | Create a user type | Yes | - | - |
| List User Types | `/api/admin/user-types` | GET | Paginated user type list | Yes | `page`, `limit`, `search`, `status`, `kind` | - |
| Get User Type | `/api/admin/user-types/{item_id}` | GET | Get user type by id | Yes | - | `item_id` |
| Update User Type | `/api/admin/user-types/{item_id}` | PUT | Update user type | Yes | - | `item_id` |
| Toggle User Type | `/api/admin/user-types/{item_id}/status?active=true` | PATCH | Active/inactive toggle | Yes | `active` | `item_id` |
| Delete User Type | `/api/admin/user-types/{item_id}` | DELETE | Delete user type | Yes | - | `item_id` |

Request payload:

```json
{"name": "Store Manager", "kind": "staff", "description": "Branch operations", "status": "active"}
```

## Masters - Branch

| API Title | Endpoint Path | Method | Description | Auth Required | Query Params | Path Variables |
|---|---|---|---|---|---|---|
| Create Branch | `/api/admin/branches` | POST | Create branch | Yes | - | - |
| List Branches | `/api/admin/branches` | GET | Paginated branch list | Yes | `page`, `limit`, `search`, `status` | - |
| Get Branch | `/api/admin/branches/{item_id}` | GET | Get branch by id | Yes | - | `item_id` |
| Update Branch | `/api/admin/branches/{item_id}` | PUT | Update branch | Yes | - | `item_id` |
| Toggle Branch | `/api/admin/branches/{item_id}/status?active=true` | PATCH | Active/inactive toggle | Yes | `active` | `item_id` |
| Delete Branch | `/api/admin/branches/{item_id}` | DELETE | Delete branch | Yes | - | `item_id` |

Request payload:

```json
{"name": "Chennai", "description": "Chennai branch", "status": "active"}
```

## Masters - Tags

| API Title | Endpoint Path | Method | Description | Auth Required | Query Params | Path Variables |
|---|---|---|---|---|---|---|
| Create Tag | `/api/admin/tags` | POST | Create tag | Yes | - | - |
| List Tags | `/api/admin/tags` | GET | Paginated tag list | Yes | `page`, `limit`, `search`, `active` | - |
| Get Tag | `/api/admin/tags/{item_id}` | GET | Get tag by id | Yes | - | `item_id` |
| Update Tag | `/api/admin/tags/{item_id}` | PUT | Update tag | Yes | - | `item_id` |
| Toggle Tag | `/api/admin/tags/{item_id}/status?active=true` | PATCH | Active/inactive toggle | Yes | `active` | `item_id` |
| Delete Tag | `/api/admin/tags/{item_id}` | DELETE | Delete tag | Yes | - | `item_id` |

Request payload:

```json
{"name": "Best Seller", "icon": "attachment/icons/tags/tag.png", "color": "#16a34a", "active": true}
```

## Masters - Product Category

| API Title | Endpoint Path | Method | Description | Auth Required | Query Params | Path Variables |
|---|---|---|---|---|---|---|
| Create Category | `/api/admin/categories` | POST | Create category or sub-category | Yes | - | - |
| List Categories | `/api/admin/categories` | GET | Paginated category list | Yes | `page`, `limit`, `search`, `active`, `parent_id` | - |
| Get Category | `/api/admin/categories/{item_id}` | GET | Get category by id | Yes | - | `item_id` |
| Update Category | `/api/admin/categories/{item_id}` | PUT | Update category | Yes | - | `item_id` |
| Toggle Category | `/api/admin/categories/{item_id}/status?active=true` | PATCH | Active/inactive toggle | Yes | `active` | `item_id` |
| Delete Category | `/api/admin/categories/{item_id}` | DELETE | Delete category | Yes | - | `item_id` |

Request payload:

```json
{"name": "Floor Cleaners", "slug": "floor-cleaners", "icon": null, "parent_id": null, "sort_order": 1, "active": true}
```

## User Management - Users

| API Title | Endpoint Path | Method | Description | Auth Required | Query Params | Path Variables |
|---|---|---|---|---|---|---|
| Create User | `/api/admin/users` | POST | Create user profile with roles and permissions | Yes | - | - |
| List Users | `/api/admin/users` | GET | Paginated user list | Yes | `page`, `limit`, `search`, `status`, `branch_id`, `user_type_id`, `role` | - |
| Get User | `/api/admin/users/{user_id}` | GET | Get user by id | Yes | - | `user_id` |
| Update User | `/api/admin/users/{user_id}` | PUT | Update user, roles, permissions | Yes | - | `user_id` |
| Toggle User | `/api/admin/users/{user_id}/status?active=true` | PATCH | Active/inactive toggle | Yes | `active` | `user_id` |
| Delete User | `/api/admin/users/{user_id}` | DELETE | Delete user profile | Yes | - | `user_id` |

Request payload:

```json
{
  "name": "Customer One",
  "email": "customer@example.com",
  "password": "Password@123",
  "phone": "9999999999",
  "user_type_id": null,
  "branch_id": null,
  "responsibilities": null,
  "status": "active",
  "roles": ["customer"],
  "permissions": []
}
```

## User Management - Staff

| API Title | Endpoint Path | Method | Description | Auth Required | Query Params | Path Variables |
|---|---|---|---|---|---|---|
| Create Staff | `/api/admin/staff` | POST | Create staff profile with branch and permissions | Yes | - | - |
| List Staff | `/api/admin/staff` | GET | Paginated staff list | Yes | `page`, `limit`, `search`, `status`, `branch_id`, `user_type_id` | - |
| Get Staff | `/api/admin/staff/{user_id}` | GET | Get staff by id | Yes | - | `user_id` |
| Update Staff | `/api/admin/staff/{user_id}` | PUT | Update staff, roles, permissions | Yes | - | `user_id` |
| Toggle Staff | `/api/admin/staff/{user_id}/status?active=true` | PATCH | Active/inactive toggle | Yes | `active` | `user_id` |
| Delete Staff | `/api/admin/staff/{user_id}` | DELETE | Delete staff profile | Yes | - | `user_id` |

Request payload:

```json
{
  "name": "Staff One",
  "email": "staff@example.com",
  "password": "Password@123",
  "phone": "8888888888",
  "user_type_id": null,
  "branch_id": null,
  "responsibilities": "Inventory and orders",
  "status": "active",
  "roles": ["staff"],
  "permissions": [
    {"screen": "products", "can_read": true, "can_write": true, "can_delete": false}
  ]
}
```

## Authentication

| API Title | Endpoint Path | Method | Description | Auth Required | Query Params | Path Variables |
|---|---|---|---|---|---|---|
| Login | `/api/auth/login` | POST | Verify user password and return access/refresh token with access control data | No | - | - |
| Refresh Token | `/api/auth/refresh` | POST | Create a new access token from a valid refresh token | No | - | - |
| Logout | `/api/auth/logout` | POST | Revoke refresh token session | No | - | - |
| Me | `/api/auth/me` | GET | Return current user access-control data from access token | Yes | - | - |

Login request:

```json
{"email": "staff@example.com", "password": "Password@123"}
```

Login response example:

```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "access_token": "<jwt-access-token>",
    "refresh_token": "<jwt-refresh-token>",
    "token_type": "bearer",
    "expires_in": 1800,
    "user": {
      "id": "<user-id>",
      "name": "Staff One",
      "email": "staff@example.com",
      "status": "active",
      "user_type": {"id": "<id>", "name": "Store Keeper", "kind": "staff"},
      "branch": {"id": "<id>", "name": "Main Branch"},
      "roles": ["staff"],
      "permissions": [
        {"screen": "products", "can_read": true, "can_write": true, "can_delete": false}
      ]
    }
  }
}
```

Refresh request:

```json
{"refresh_token": "<jwt-refresh-token>"}
```

Logout request:

```json
{"refresh_token": "<jwt-refresh-token>"}
```

## Product Management - Products

| API Title | Endpoint Path | Method | Description | Auth Required | Query Params | Path Variables |
|---|---|---|---|---|---|---|
| Create Product | `/api/admin/products` | POST | Create simple, variable, or bundle product | Yes | - | - |
| List Products | `/api/admin/products` | GET | Paginated product list | Yes | `page`, `limit`, `search`, `active`, `category_id`, `product_type`, `tag_id` | - |
| Get Product | `/api/admin/products/{product_id}` | GET | Get product with tags, variants, images, bundle items | Yes | - | `product_id` |
| Update Product | `/api/admin/products/{product_id}` | PUT | Update product and child rows | Yes | - | `product_id` |
| Toggle Product | `/api/admin/products/{product_id}/status?active=true` | PATCH | Active/inactive toggle | Yes | `active` | `product_id` |
| Delete Product | `/api/admin/products/{product_id}` | DELETE | Delete product | Yes | - | `product_id` |

Request payload:

```json
{
  "name": "Spotless Floor Cleaner",
  "slug": "spotless-floor-cleaner",
  "description": "High quality floor cleaner",
  "highlights": ["Fresh fragrance", "Fast action"],
  "category_id": null,
  "product_type": "simple",
  "sku": "SS-FLOOR-001",
  "barcode": "890000000001",
  "manufacturer": "Spotless Solutions",
  "hsn": "3402",
  "gst_percent": 18,
  "actual_price": 29900,
  "selling_price": 24900,
  "discount_percent": 10,
  "quantity_available": 100,
  "image": "attachment/images/products/product.jpg",
  "video_demo": "attachment/videos/products/demo.mp4",
  "enable_rating": true,
  "show_rating": true,
  "active": true,
  "tag_ids": [],
  "variants": [],
  "images": [
    {"url": "attachment/images/products/product.jpg", "alt": "Floor cleaner", "sort_order": 1}
  ],
  "bundle_items": []
}
```

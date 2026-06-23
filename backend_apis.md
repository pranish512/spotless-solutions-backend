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

---

## Cart

The Cart endpoints serve both **authenticated users** (via `Authorization: Bearer <token>`) and **guest sessions** (via `X-Session-Id: <uuid>` header). The backend resolves the active cart in this priority order. On login, any guest cart matching the supplied `X-Session-Id` is automatically merged into the user's cart.

Common headers:

```http
Authorization: Bearer <token>      # for logged-in users
X-Session-Id: <device-uuid>        # for guests; can also be sent alongside Authorization
Content-Type: application/json
```

| API Title | Endpoint | Method | Description | Auth | Path / Query | Body |
|---|---|---|---|---|---|---|
| Get Cart | `/api/cart` | GET | Active cart with items + subtotal | Bearer OR X-Session-Id | — | — |
| Add Item | `/api/cart/items` | POST | Add or increment an item | Bearer OR X-Session-Id | — | `{product_id, variant_id?, quantity}` |
| Get Item | `/api/cart/items/{item_id}` | GET | Single cart item | Bearer OR X-Session-Id | `item_id` | — |
| Update Item | `/api/cart/items/{item_id}` | PATCH | Change quantity and/or variant | Bearer OR X-Session-Id | `item_id` | `{quantity?, variant_id?}` |
| Remove Item | `/api/cart/items/{item_id}` | DELETE | Remove a single item | Bearer OR X-Session-Id | `item_id` | — |
| Clear Cart | `/api/cart` | DELETE | Empty the active cart | Bearer OR X-Session-Id | — | — |
| Merge Carts | `/api/cart/merge` | POST | Explicitly merge a guest session into the user's cart | Bearer (required) | — | `{session_id}` |

**Sample success response (`GET /api/cart`):**

```json
{
  "success": true,
  "message": "Cart fetched successfully",
  "data": {
    "id": "1f02...",
    "user_id": "5e0b...",
    "session_id": null,
    "status": "active",
    "items": [
      {
        "id": "abc1...",
        "product_id": "p001...",
        "variant_id": null,
        "product_name": "Premium Multi-Surface Cleaner 500ml",
        "product_slug": "premium-multi-surface-cleaner-500ml",
        "product_image": "attachment/images/products/cleaner.jpg",
        "quantity": 2,
        "unit_price": 249,
        "line_total": 498
      }
    ],
    "item_count": 2,
    "subtotal": 498,
    "currency": "INR"
  }
}
```

---

## Customer Addresses

| API Title | Endpoint | Method | Description | Auth | Path / Query | Body |
|---|---|---|---|---|---|---|
| List Addresses | `/api/user/addresses` | GET | Paginated list, default address first | Bearer | `?page=1&limit=50` | — |
| Create Address | `/api/user/addresses` | POST | Create address; can be marked default | Bearer | — | `{label, full_name, line1, line2?, city, state, pincode, country, phone, is_default?}` |
| Get Address | `/api/user/addresses/{address_id}` | GET | Detail by id (owner only) | Bearer | `address_id` | — |
| Update Address | `/api/user/addresses/{address_id}` | PUT | Partial update | Bearer | `address_id` | Any subset of create fields |
| Set Default | `/api/user/addresses/{address_id}/default` | PATCH | Mark address as default (auto-unsets prior) | Bearer | `address_id` | — |
| Delete Address | `/api/user/addresses/{address_id}` | DELETE | Owner-only deletion | Bearer | `address_id` | — |

**Sample request body (`POST /api/user/addresses`):**

```json
{
  "label": "Home",
  "full_name": "Anita Sharma",
  "line1": "12 MG Road",
  "city": "Bengaluru",
  "state": "KA",
  "pincode": "560001",
  "country": "India",
  "phone": "+91 98765 43210",
  "is_default": true
}
```

---

## Wishlist

| API Title | Endpoint | Method | Description | Auth | Path / Query | Body |
|---|---|---|---|---|---|---|
| List Wishlist | `/api/user/wishlist` | GET | User's wishlist with product details | Bearer | `?page=1&limit=50` | — |
| Add Product | `/api/user/wishlist` | POST | Idempotent — re-adds return existing row | Bearer | — | `{product_id}` |
| Remove Product | `/api/user/wishlist/product/{product_id}` | DELETE | Remove by product id (frontend-friendly toggle) | Bearer | `product_id` | — |
| Clear Wishlist | `/api/user/wishlist` | DELETE | Remove all entries for the user | Bearer | — | — |

**Sample item shape:**

```json
{
  "id": "wl001...",
  "product_id": "p001...",
  "product_name": "Premium Multi-Surface Cleaner 500ml",
  "product_slug": "premium-multi-surface-cleaner-500ml",
  "product_image": "attachment/images/products/cleaner.jpg",
  "product_price": 249,
  "product_actual_price": 499,
  "product_active": true,
  "created_at": "2026-06-18T12:34:56Z"
}
```

---

## Customer Orders

Customers place orders from their active cart. The status flow is:
`pending → confirmed → accepted → processing → dispatched → out_for_delivery → delivered`
plus terminal states `cancelled`, `rejected`, `refunded`. Customers can cancel only while status is `pending|confirmed|accepted|processing`.

| API Title | Endpoint | Method | Description | Auth | Path / Query | Body |
|---|---|---|---|---|---|---|
| Place Order | `/api/user/orders` | POST | Create order from active cart, mark cart `ordered`, initiate payment | Bearer | — | `{shipping_address_id, billing_address_id?, payment_method (upi\|card\|cod), notes?}` |
| List My Orders | `/api/user/orders` | GET | Paginated, optional status filter | Bearer | `?page=1&limit=10&status=` | — |
| Get Order Detail | `/api/user/orders/{order_id}` | GET | Detail with items, history, payment | Bearer | `order_id` | — |
| Cancel Order | `/api/user/orders/{order_id}/cancel` | POST | Customer-side cancel (only pre-dispatch) | Bearer | `order_id` | `{reason}` |
| Download Invoice | `/api/user/orders/{order_id}/invoice` | GET | Printable invoice (HTML; print → PDF) | Bearer | `order_id` | — |

**Sample request body (`POST /api/user/orders`):**

```json
{
  "shipping_address_id": "addr001...",
  "billing_address_id": null,
  "payment_method": "upi",
  "notes": "Please call before delivery"
}
```

**Sample success response (`POST /api/user/orders`):**

```json
{
  "success": true,
  "message": "Order placed successfully",
  "data": {
    "id": "ord001...",
    "order_number": "ORD-A1B2C3D4",
    "user_id": "5e0b...",
    "status": "pending",
    "subtotal": 498,
    "discount_total": 0,
    "tax_total": 90,
    "shipping_total": 0,
    "grand_total": 588,
    "currency": "INR",
    "placed_at": "2026-06-18T12:34:56Z",
    "expected_delivery_at": "2026-06-23T12:34:56Z",
    "items": [...],
    "status_history": [
      {"from_status": null, "to_status": "pending", "changed_by": "5e0b...", "note": "Order placed", "created_at": "..."}
    ],
    "payment": {"id": "...", "provider": "upi", "amount": 588, "status": "initiated"}
  }
}
```

---

## Admin Orders

Requires `orders` screen permission (`read` for view, `write` for state transitions, `delete` to delete).

| API Title | Endpoint | Method | Description | Auth | Path / Query | Body |
|---|---|---|---|---|---|---|
| List All Orders | `/api/admin/orders` | GET | All orders with filters | Bearer + `orders:read` | `?page=1&limit=10&status=&search=` | — |
| Get Order | `/api/admin/orders/{order_id}` | GET | Detail (any user) | Bearer + `orders:read` | `order_id` | — |
| Update Status | `/api/admin/orders/{order_id}/status` | PATCH | Move to next valid status (state-machine guarded) | Bearer + `orders:write` | `order_id` | `{status, note?}` |
| Accept Order | `/api/admin/orders/{order_id}/accept` | POST | Shortcut: → accepted | Bearer + `orders:write` | `order_id` | — |
| Reject Order | `/api/admin/orders/{order_id}/reject` | POST | → rejected with reason | Bearer + `orders:write` | `order_id` | `{reason}` |
| Cancel Order | `/api/admin/orders/{order_id}/cancel` | POST | Admin-side cancel with reason | Bearer + `orders:write` | `order_id` | `{reason}` |
| Delete Order | `/api/admin/orders/{order_id}` | DELETE | Hard delete; cascades to items/history/shipments | Bearer + `orders:delete` | `order_id` | — |

**Valid status values:** `pending`, `confirmed`, `accepted`, `processing`, `dispatched`, `out_for_delivery`, `delivered`, `cancelled`, `rejected`, `refunded`.

**Allowed transitions** (the backend rejects everything else with 400):

```
pending           → confirmed | cancelled | rejected
confirmed         → accepted  | cancelled | rejected
accepted          → processing | cancelled
processing        → dispatched | cancelled
dispatched        → out_for_delivery
out_for_delivery  → delivered
delivered         → refunded
```

---

## Payments

Order placement auto-creates a `Payment` row in `initiated` status with `provider` = the chosen method. These endpoints let admins (and later, payment-gateway webhooks) manage payment records.

| API Title | Endpoint | Method | Description | Auth | Path / Query | Body |
|---|---|---|---|---|---|---|
| List Payments | `/api/admin/payments` | GET | Paginated, optional status filter | Bearer + `orders:read` | `?page=1&limit=20&status=` | — |
| Create Payment | `/api/admin/payments` | POST | Add a retry / additional payment for an order | Bearer + `orders:write` | — | `{order_id, method (upi\|card\|cod), amount?, provider_payment_id?}` |
| Get Payment | `/api/admin/payments/{payment_id}` | GET | Detail | Bearer + `orders:read` | `payment_id` | — |
| Update Status | `/api/admin/payments/{payment_id}/status` | PATCH | Mark success/failed/refunded; sets `paid_at` automatically on success | Bearer + `orders:write` | `payment_id` | `{status, provider_payment_id?, raw_response?}` |

**Status values accepted** (aliases mapped to canonical enum):

| Input | Canonical |
|---|---|
| `pending`, `initiated` | `initiated` |
| `success`, `succeeded` | `succeeded` |
| `failed` | `failed` |
| `refunded` | `refunded` |

**Sample status update body:**

```json
{
  "status": "success",
  "provider_payment_id": "pay_NfV1234567",
  "raw_response": {"event": "payment.captured", "amount": 58800, "currency": "INR"}
}
```

---

## Headers reference

| Header | When sent | Purpose |
|---|---|---|
| `Authorization: Bearer <jwt>` | All authenticated requests | Identifies the user; required for admin endpoints |
| `X-Session-Id: <device-uuid>` | Cart endpoints from guests; passed by frontend on login | Identifies guest sessions and feeds the cart-merge flow |
| `Content-Type: application/json` | All POST/PUT/PATCH with JSON body | Standard JSON parsing |
| `Content-Type: multipart/form-data` | File-upload endpoints (services, products) | UploadFile + Form fields |

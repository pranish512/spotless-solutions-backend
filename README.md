# Spotless Solutions Backend

FastAPI backend scaffolded for PostgreSQL, async SQLAlchemy, environment-based configuration, and clean API growth.

## Folder structure

```text
spotless-solution-backend/
+-- .env
+-- .env.example
+-- .gitignore
+-- requirements.txt
+-- README.md
+-- app/
    +-- main.py
    +-- api/
    |   +-- v1/
    |       +-- api.py
    |       +-- router.py
    |       +-- endpoints/
    |           +-- health.py
    |           +-- orders.py
    |           +-- services.py
    +-- core/
    |   +-- config.py
    +-- db/
    |   +-- base.py
    |   +-- database.py
    |   +-- init_db.py
    +-- models/
    |   +-- base.py
    |   +-- order.py
    |   +-- service.py
    +-- schemas/
        +-- health.py
        +-- order.py
        +-- service.py
```

## Setup

1. Create and activate a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies.

```powershell
pip install -r requirements.txt
```

3. Update `.env` with your local PostgreSQL credentials.

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=spotless_solutions
DB_USER=postgres
DB_PASSWORD=postgres
```

4. Start the API.

```powershell
uvicorn app.main:app --reload
```

5. For local development only, create tables directly from SQLAlchemy models if you are not using migrations yet.

```powershell
python -m app.db.init_db
```

6. Open the API docs.

```text
http://127.0.0.1:8000/docs
```

## Flow

- `app/core/config.py` loads and validates environment variables from `.env`.
- `app/db/database.py` builds the async PostgreSQL URL and exposes `get_db` for route dependencies.
- `app/db/init_db.py` can create local development tables from the SQLAlchemy metadata.
- `app/main.py` creates the FastAPI app, enables CORS for the frontend, and registers `/api/v1` routes.
- `app/api/v1/endpoints` contains route modules. Add one file per domain area as the app grows.
- `app/models` holds SQLAlchemy database models.
- `app/schemas` holds Pydantic request and response models.

## Current endpoints

- `GET /` - root message
- `GET /api/v1/health` - basic application health check
- `GET /api/v1/health/db` - PostgreSQL connection check
- `GET /api/v1/services` - sample frontend-friendly API response
- `GET /api/v1/orders/` - list orders
- `POST /api/v1/orders/` - create an order

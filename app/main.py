import time
from uuid import uuid4

from fastapi import FastAPI
from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.config import get_config
from app.core.logger import format_payload, logger
from app.routers.api import api_router
from app.utils.request_context import set_public_base_url
from app.utils.storage import ATTACHMENT_ROOT, ATTACHMENT_URL_PREFIX

config = get_config()

app = FastAPI(
    title=config.app_name,
    debug=config.debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded files (images, brochures) at /attachment/*.
# Create the directory first so StaticFiles doesn't fail on a fresh checkout.
ATTACHMENT_ROOT.mkdir(parents=True, exist_ok=True)
app.mount(
    f"/{ATTACHMENT_URL_PREFIX}",
    StaticFiles(directory=str(ATTACHMENT_ROOT)),
    name="attachment",
)

app.include_router(api_router)


@app.middleware("http")
async def request_log_middleware(request: Request, call_next):
    # Capture the caller-facing origin so serializers can build absolute asset
    # URLs (products/services/etc.) that match how the browser reached us —
    # respects X-Forwarded-Proto/Host via uvicorn's proxy_headers, so prod
    # behind nginx emits https:// automatically without any hardcoded host.
    base_url = str(request.base_url).rstrip("/")
    set_public_base_url(base_url or None)

    request_id = str(uuid4())
    started_at = time.perf_counter()
    body = b""

    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        body = await request.body()

        async def receive():
            return {"type": "http.request", "body": body, "more_body": False}

        request._receive = receive

    payload = format_payload(body, request.headers.get("content-type", ""))
    logger.info(
        # "Web Request - request_id=%s method=%s path=%s client=%s payload=%s",
        "Web-call method=%s path=%s client=%s payload=%s",
        # request_id,
        request.method,
        request.url.path,
        request.client.host if request.client else "unknown",
        payload,
    )

    try:
        response = await call_next(request)
    except Exception as exc:
        duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
        logger.error(
            "API request failed - request_id=%s method=%s path=%s duration_ms=%s - Error: %s - %s",
            request_id,
            request.method,
            request.url.path,
            duration_ms,
            exc.__class__.__name__,
            str(exc),
            exc_info=True,
        )
        raise

    duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
    logger.info(
        "Response status - request_id=%s method=%s path=%s status_code=%s duration_ms=%s",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    logger.error(
        "API HTTP error - method=%s path=%s status_code=%s - Error: %s",
        request.method,
        request.url.path,
        exc.status_code,
        exc.detail,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "message": str(exc.detail)},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    logger.error(
        "Validation failed - method=%s path=%s - Error: %s",
        request.method,
        request.url.path,
        exc.errors(),
    )
    return JSONResponse(
        status_code=422,
        content={"success": False, "message": "Validation failed", "errors": exc.errors()},
    )


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError) -> JSONResponse:
    logger.error(
        "DB integrity error - method=%s path=%s - Error: %s",
        request.method,
        request.url.path,
        str(exc.orig) if exc.orig else str(exc),
    )
    return JSONResponse(
        status_code=409,
        content={"success": False, "message": "Database conflict. Please check duplicate or related data."},
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.error(
        "DB error. - method=%s path=%s - Error: %s",
        request.method,
        request.url.path,
        str(exc),
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": "Database error occurred"},
    )


@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unexpected API error - method=%s path=%s - Error: %s - %s",
        request.method,
        request.url.path,
        exc.__class__.__name__,
        str(exc),
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": "Internal server error"},
    )


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Welcome to the Spotless Solutions API"}

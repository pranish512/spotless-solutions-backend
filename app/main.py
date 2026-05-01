from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.api import api_router
from app.core.config import get_config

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

app.include_router(api_router, prefix=config.api_v1_prefix)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Welcome to the Spotless Solutions API"}

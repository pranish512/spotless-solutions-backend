import uvicorn
from app.core.config import get_config

config = get_config()

if __name__ == "__main__":
    uvicorn.run(
        app="app.main:app",
        host=config.app_host,
        port=config.app_port,
        reload=True,
        # Trust X-Forwarded-Proto/Host from nginx so request.base_url reflects
        # the caller-facing scheme (https:// in prod). Without this, asset URLs
        # would come back as http://127.0.0.1 even when the browser hit https.
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
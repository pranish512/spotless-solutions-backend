import uvicorn
from app.core.config import get_config

config = get_config()

if __name__ == "__main__":
    uvicorn.run(
        app="app.main:app",
        host=config.app_host,
        port=config.app_port,
        reload=True  
    )
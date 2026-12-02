"""Run the iNav production server: ``python run.py``."""

import uvicorn

from backend.app.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "backend.app.main:app",
        host=str(settings.app.get("host", "0.0.0.0")),
        port=int(settings.app.get("port", 8000)),
        reload=bool(settings.app.get("debug", False)),
        log_level="debug" if settings.app.get("debug") else "info",
    )

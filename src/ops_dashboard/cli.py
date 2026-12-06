import logging

import uvicorn

from ops_dashboard.config import Settings
from ops_dashboard.log_config import configure_logging

logger = logging.getLogger("ops_dashboard")


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    logger.info("starting service", extra={"app_env": settings.app_env})
    uvicorn.run(
        "ops_dashboard.app:app",
        host=settings.host,
        port=settings.port,
    )

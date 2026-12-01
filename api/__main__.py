"""Run the API with env-driven settings: `python -m api`."""

from __future__ import annotations

import uvicorn

from src.config import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "api.app:create_app",
        factory=True,
        host=settings.app.host,
        port=settings.app.port,
        reload=settings.is_development,
        log_config=None,  # logging is configured in the lifespan
    )


if __name__ == "__main__":
    main()
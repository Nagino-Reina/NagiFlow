"""Start the backend: python -m nagiflow, or the command nagiflow."""

import uvicorn

from nagiflow.api.app import create_app
from nagiflow.logs import configure_logs
from nagiflow.settings import get_settings


def main() -> None:
    settings = get_settings()
    configure_logs(settings.data_folder)
    uvicorn.run(
        create_app(data_folder=settings.data_folder),
        host="127.0.0.1",
        port=settings.port,
        log_config=None,
    )


if __name__ == "__main__":
    main()

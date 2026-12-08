"""The backend's log: a few files of limited size, and the console."""

import logging.config
from pathlib import Path

FILE_BYTES = 5 * 1024 * 1024
FILES_KEPT = 3


def configure_logs(data_folder: Path) -> Path:
    folder = data_folder / "logs"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "backend.log"
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "line": {
                    "format": "%(asctime)s %(levelname)s %(name)s: %(message)s",
                }
            },
            "handlers": {
                "file": {
                    "class": "logging.handlers.RotatingFileHandler",
                    "filename": str(path),
                    "maxBytes": FILE_BYTES,
                    "backupCount": FILES_KEPT,
                    "encoding": "utf-8",
                    "formatter": "line",
                },
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "line",
                },
            },
            "root": {"level": "INFO", "handlers": ["file", "console"]},
        }
    )
    return path

"""The backend's settings, read once from the environment."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def default_data_folder() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    base = Path(local) if local else Path.home() / "AppData" / "Local"
    return base / "NagiFlow"


def default_module_folders() -> list[Path]:
    return [Path(__file__).resolve().parents[2] / "modules"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NAGIFLOW_")

    data_folder: Path = Field(default_factory=default_data_folder)
    module_folders: Annotated[list[Path], NoDecode] = Field(
        default_factory=default_module_folders
    )
    port: int = Field(default=8000, ge=1, le=65535)

    @field_validator("module_folders", mode="before")
    @classmethod
    def split_folders(cls, value: object) -> object:
        if isinstance(value, str):
            return [part for part in value.split(";") if part.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()

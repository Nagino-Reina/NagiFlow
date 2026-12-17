"""The settings the creator changes while the tool runs."""

from datetime import datetime, timedelta
from typing import Annotated, Any

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from nagiflow.operations.work import Change
from nagiflow.store import tables
from nagiflow.store.startup import Store

DEFAULTS: dict[str, Any] = {
    "removal_period_days": 30,
    "queue_paused": False,
    "idle_module_minutes": 10,
}


class Settings(BaseModel):
    removal_period_days: int | None
    queue_paused: bool
    idle_module_minutes: int | None
    warnings: list[str]


class SettingsUpdate(BaseModel):
    removal_period_days: Annotated[int, Field(ge=1)] | None = None
    # Left out it keeps its value; it cannot be cleared.
    queue_paused: bool = Field(default=None)  # type: ignore[assignment]
    idle_module_minutes: Annotated[int, Field(ge=1)] | None = None


def read_setting(session: Session, key: str) -> Any:
    row = session.get(tables.Setting, key)
    return DEFAULTS[key] if row is None else row.value


def removal_period(session: Session) -> timedelta | None:
    days = read_setting(session, "removal_period_days")
    return None if days is None else timedelta(days=days)


def queue_paused(session: Session) -> bool:
    return bool(read_setting(session, "queue_paused"))


def idle_module_period(session: Session) -> timedelta | None:
    minutes = read_setting(session, "idle_module_minutes")
    return None if minutes is None else timedelta(minutes=minutes)


def deletes_at(
    removed_at: datetime | None, period: timedelta | None
) -> datetime | None:
    if removed_at is None or period is None:
        return None
    return removed_at + period


def get_settings(session: Session, store: Store) -> Settings:
    return Settings(
        removal_period_days=read_setting(session, "removal_period_days"),
        queue_paused=read_setting(session, "queue_paused"),
        idle_module_minutes=read_setting(session, "idle_module_minutes"),
        warnings=list(store.warnings),
    )


def update_settings(change: Change, store: Store, update: SettingsUpdate) -> Settings:
    for key in update.model_fields_set:
        value = getattr(update, key)
        row = change.session.get(tables.Setting, key)
        if row is None:
            change.session.add(tables.Setting(key=key, value=value))
        else:
            row.value = value
    change.session.flush()
    change.record("settings", [])
    change.notify("settings")
    # The dates on which removed content is deleted follow the period.
    change.notify("removed-items")
    return get_settings(change.session, store)

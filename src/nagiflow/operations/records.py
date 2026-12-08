"""What the operations on records share: their errors, their values in the
record of changes and the search by part of a name."""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, StringConstraints
from sqlalchemy import ColumnElement
from sqlalchemy.orm import InstrumentedAttribute

from nagiflow.api.problems import ProblemError

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Ids(BaseModel):
    ids: list[UUID]


def not_found(noun: str, id: object) -> ProblemError:
    return ProblemError(
        404, f"{noun}_not_found", f"{noun.capitalize()} not found", f"No {noun} {id}"
    )


def conflict(code: str, title: str, detail: str | None = None) -> ProblemError:
    return ProblemError(409, code, title, detail)


def removed(noun: str, id: object) -> ProblemError:
    return conflict(
        f"{noun}_removed",
        f"{noun.capitalize()} is removed",
        f"The {noun} {id} is removed; restore it first",
    )


def not_removed(noun: str, id: object) -> ProblemError:
    return conflict(
        f"{noun}_not_removed",
        f"{noun.capitalize()} is not removed",
        f"The {noun} {id} is in use",
    )


def name_contains(column: InstrumentedAttribute[Any], text: str) -> ColumnElement[bool]:
    return column.contains(text, autoescape=True)


def time_text(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat()


def text_time(value: str | None) -> datetime | None:
    return None if value is None else datetime.fromisoformat(value)


def difference(
    resource: str, id: UUID, before: dict[str, Any], after: dict[str, Any]
) -> dict[str, Any] | None:
    """The entry of a record in an action's changes: the members that differ,
    with the values they had and the values they got."""
    members = [member for member in after if before[member] != after[member]]
    if not members:
        return None
    return {
        "resource": resource,
        "id": str(id),
        "before": {member: before[member] for member in members},
        "after": {member: after[member] for member in members},
    }


def created(resource: str, id: UUID, record: dict[str, Any]) -> dict[str, Any]:
    return {"resource": resource, "id": str(id), "before": None, "after": record}


def deleted(resource: str, id: UUID, record: dict[str, Any]) -> dict[str, Any]:
    return {"resource": resource, "id": str(id), "before": record, "after": None}

"""Licences: recorded statements of terms that assets carry."""

from typing import Any, Literal, Self
from uuid import UUID

from pydantic import BaseModel, Field, model_validator
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from nagiflow.api.problems import ProblemError
from nagiflow.operations.paging import Page
from nagiflow.operations.records import (
    Name,
    conflict,
    difference,
    name_contains,
    not_found,
)
from nagiflow.operations.work import Change
from nagiflow.store import tables

CommercialUse = Literal["allowed", "forbidden", "conditional", "unknown"]
Attribution = Literal["required", "not_required", "unknown"]

MEMBERS = (
    "spdx_id",
    "name",
    "text_location",
    "commercial_use",
    "attribution",
    "other_conditions",
)


class Licence(BaseModel):
    id: UUID
    spdx_id: str | None
    name: str | None
    text_location: str | None
    commercial_use: CommercialUse
    attribution: Attribution
    other_conditions: str | None
    entered_by: str


class NewLicence(BaseModel):
    spdx_id: Name | None = None
    name: Name | None = None
    text_location: str | None = None
    commercial_use: CommercialUse = "unknown"
    attribution: Attribution = "unknown"
    other_conditions: str | None = None

    @model_validator(mode="after")
    def identified(self) -> Self:
        if self.spdx_id is None and self.name is None:
            raise ValueError("one of spdx_id and name is needed")
        return self


class LicenceUpdate(BaseModel):
    spdx_id: Name | None = None
    name: Name | None = None
    text_location: str | None = None
    commercial_use: CommercialUse = Field(default=None)  # type: ignore[assignment]
    attribution: Attribution = Field(default=None)  # type: ignore[assignment]
    other_conditions: str | None = None


class LicenceEdits:
    """How undo and redo read and set a licence."""

    def read(self, session: Session, id: UUID) -> dict[str, Any] | None:
        row = session.get(tables.Licence, id)
        if row is None:
            return None
        return {member: getattr(row, member) for member in MEMBERS}

    def write(self, session: Session, id: UUID, values: dict[str, Any]) -> list[str]:
        row = session.get(tables.Licence, id)
        assert row is not None
        result = {"spdx_id": row.spdx_id, "name": row.name} | values
        if result["spdx_id"] is None and result["name"] is None:
            return list(values)
        for member, value in values.items():
            setattr(row, member, value)
        return []


EDITS = LicenceEdits()


def answer(row: tables.Licence) -> Licence:
    return Licence(
        id=row.id,
        entered_by=row.entered_by,
        **{member: getattr(row, member) for member in MEMBERS},
    )


def find_licence(session: Session, id: UUID) -> tables.Licence:
    row = session.get(tables.Licence, id)
    if row is None:
        raise not_found("licence", id)
    return row


def list_licences(session: Session, q: str | None = None) -> Page[Licence]:
    query = select(tables.Licence)
    if q:
        query = query.where(
            or_(
                name_contains(tables.Licence.spdx_id, q),
                name_contains(tables.Licence.name, q),
            )
        )
    rows = session.scalars(
        query.order_by(
            tables.Licence.spdx_id.is_(None),
            tables.Licence.spdx_id,
            tables.Licence.name,
        )
    ).all()
    return Page(items=[answer(row) for row in rows])


def create_licence(change: Change, new: NewLicence) -> Licence:
    row = tables.Licence(entered_by="creator", **new.model_dump())
    change.session.add(row)
    change.session.flush()
    change.record("licences", [(row.id, row.spdx_id or row.name or "")])
    change.notify("licences", row.id)
    return answer(row)


def update_licence(change: Change, id: UUID, update: LicenceUpdate) -> Licence:
    session = change.session
    row = find_licence(session, id)
    if row.entered_by != "creator":
        raise conflict(
            "licence_not_editable",
            "The licence cannot be changed",
            f"The licence {id} was entered by a {row.entered_by}",
        )
    before = EDITS.read(session, id)
    for member in update.model_fields_set:
        setattr(row, member, getattr(update, member))
    if row.spdx_id is None and row.name is None:
        raise ProblemError(
            422,
            "invalid_request",
            "The request is not valid",
            "one of spdx_id and name is needed",
        )
    session.flush()
    after = EDITS.read(session, id)
    assert before is not None and after is not None
    entry = difference("licences", id, before, after)
    if entry is not None:
        change.record(
            "licences", [(id, row.spdx_id or row.name or "")], changes=[entry]
        )
        change.notify("licences", id)
        # An asset is answered with its licence in full.
        change.notify("assets")
    return answer(row)

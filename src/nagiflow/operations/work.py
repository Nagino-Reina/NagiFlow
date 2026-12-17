"""The session of one request or one unit of work, and the one way to write
with it."""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Any, Protocol, Self
from uuid import UUID

from sqlalchemy.orm import Session

from nagiflow.store.startup import Store
from nagiflow.store.tables import Action, ProgressEvent

NAMED_IN_SUMMARY = 3


class Notices(Protocol):
    def send_changed(
        self, operation: str, resource: str, id: str | None = None
    ) -> None: ...

    def send_progress(self, id: int, data: dict[str, Any]) -> None: ...


def progress_data(event: ProgressEvent) -> dict[str, Any]:
    """What a progress event carries to the browser."""
    return {
        "task_id": str(event.task_id),
        "subtask_id": None if event.subtask_id is None else str(event.subtask_id),
        "kind": event.kind,
        "payload": event.payload,
    }


def summarise(resource: str, records: Sequence[tuple[UUID, str]]) -> dict[str, Any]:
    return {
        "resource": resource,
        "items": [
            {"id": str(id), "name": name} for id, name in records[:NAMED_IN_SUMMARY]
        ],
        "count": len(records),
    }


class Change:
    """One write transaction: what an operation uses to record its action and
    to name what it changed."""

    def __init__(self, session: Session, operation: str, origin: str) -> None:
        self.session = session
        self.operation = operation
        self.origin = origin
        self._changed: dict[str, set[str | None]] = {}
        self._progress: list[ProgressEvent] = []

    def progress(
        self,
        task_id: UUID,
        kind: str,
        payload: dict[str, Any],
        subtask_id: UUID | None = None,
    ) -> None:
        """Writes a progress event, which is sent once the change is kept."""
        event = ProgressEvent(
            task_id=task_id, subtask_id=subtask_id, kind=kind, payload=payload
        )
        self.session.add(event)
        self._progress.append(event)

    def progress_events(self) -> list[tuple[int, dict[str, Any]]]:
        return [(event.id, progress_data(event)) for event in self._progress]

    def notify(self, resource: str, id: UUID | None = None) -> None:
        self._changed.setdefault(resource, set()).add(None if id is None else str(id))

    def record(
        self,
        resource: str,
        records: Sequence[tuple[UUID, str]],
        *,
        project_id: UUID | None = None,
        changes: list[dict[str, Any]] | None = None,
        applies_to: int | None = None,
        summary: dict[str, Any] | None = None,
    ) -> Action:
        action = Action(
            project_id=project_id,
            operation=self.operation,
            origin=self.origin,
            summary=summary or summarise(resource, records),
            changes=changes,
            applies_to=applies_to,
        )
        self.session.add(action)
        self.session.flush()
        self.notify("actions")
        return action

    def notices(self) -> list[tuple[str, str | None]]:
        """One notice for each resource: with the identifier when one record
        of it changed, without when several did."""
        return [
            (resource, next(iter(ids)) if len(ids) == 1 else None)
            for resource, ids in self._changed.items()
        ]


class Work:
    def __init__(
        self, store: Store, notices: Notices | None = None, origin: str = "screen"
    ) -> None:
        self.store = store
        self.origin = origin
        self._notices = notices
        self._session: Session | None = None

    @property
    def session(self) -> Session:
        if self._session is None:
            self._session = self.store.database.session()
        return self._session

    @contextmanager
    def change(self, operation: str) -> Iterator[Change]:
        """Holds the lock of the one writer from before the first statement
        until after the commit, then sends the notices."""
        with self.store.database.write_lock:
            # A transaction begun by an earlier read would see the data as it
            # was then, and its write would fail once another has written.
            self.session.rollback()
            change = Change(self.session, operation, self.origin)
            try:
                yield change
                self.session.flush()
                progress = change.progress_events()
                self.session.commit()
            except BaseException:
                self.session.rollback()
                raise
            # Sent before the next writer can commit, so that the events
            # leave in the order of their identifiers.
            if self._notices is not None:
                for id, data in progress:
                    self._notices.send_progress(id, data)
        if self._notices is not None:
            for resource, id in change.notices():
                self._notices.send_changed(operation, resource, id)

    def close(self) -> None:
        if self._session is not None:
            self._session.close()
            self._session = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

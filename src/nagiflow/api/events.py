"""The event stream: one connection per browser, fed by every operation."""

import asyncio
from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from nagiflow.api.problems import DEFAULT_RESPONSE
from nagiflow.operations.nature import Nature, declared
from nagiflow.operations.work import Work, progress_data
from nagiflow.store.startup import Store
from nagiflow.store.tables import ProgressEvent


def progress_event(id: int, data: dict[str, Any]) -> ServerSentEvent:
    return ServerSentEvent(event="progress", id=str(id), data=data)


class EventSender:
    """Passes each event to every open connection. Nothing is kept for a
    connection that opens later."""

    def __init__(self) -> None:
        self._connections: set[asyncio.Queue[ServerSentEvent]] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind(self, loop: asyncio.AbstractEventLoop) -> None:
        """Names the event loop the connections live on, so that an event
        sent from a worker thread is handed over to it."""
        self._loop = loop

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    def send_changed(
        self, operation: str, resource: str, id: str | None = None
    ) -> None:
        event = ServerSentEvent(
            event="changed",
            data={"operation": operation, "resource": resource, "id": id},
        )
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            # A queue of asyncio is not safe to use from another thread.
            if self._loop is not None:
                self._loop.call_soon_threadsafe(self._send, event)
        else:
            self._send(event)

    def send_progress(self, id: int, data: dict[str, Any]) -> None:
        event = progress_event(id, data)
        # Always handed over the same way, also from the loop's own thread,
        # so that the events arrive in the order they were sent in.
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._send, event)
        else:
            self._send(event)

    def _send(self, event: ServerSentEvent) -> None:
        for queue in self._connections:
            queue.put_nowait(event)

    def connect(self) -> asyncio.Queue[ServerSentEvent]:
        queue: asyncio.Queue[ServerSentEvent] = asyncio.Queue()
        self._connections.add(queue)
        return queue

    def disconnect(self, queue: asyncio.Queue[ServerSentEvent]) -> None:
        self._connections.discard(queue)

    async def follow(self) -> AsyncIterator[ServerSentEvent]:
        queue = self.connect()
        try:
            while True:
                yield await queue.get()
        finally:
            self.disconnect(queue)


def get_event_sender(request: Request) -> EventSender:
    sender: EventSender = request.app.state.event_sender
    return sender


Events = Annotated[EventSender, Depends(get_event_sender)]

router = APIRouter()


def progress_after(store: Store, last: int) -> list[tuple[int, dict[str, Any]]]:
    with Work(store) as work:
        rows = work.session.scalars(
            select(ProgressEvent)
            .where(ProgressEvent.id > last)
            .order_by(ProgressEvent.id)
        )
        return [(row.id, progress_data(row)) for row in rows]


@router.get(
    "/api/events",
    response_class=EventSourceResponse,
    responses=DEFAULT_RESPONSE,
    openapi_extra=declared(Nature.READS),
)
async def follow_events(
    request: Request,
    events: Events,
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
) -> AsyncIterator[Any]:
    # A proxy on the way may hold the answer back until its first bytes, and
    # the browser takes the connection as open only then.
    yield ServerSentEvent(comment="open")
    # Connected before the rows are read, so that no event falls between
    # the two; one that is in both is sent once.
    queue = events.connect()
    try:
        sent = 0
        store: Store | None = request.app.state.store
        if last_event_id is not None and last_event_id.isdecimal() and store:
            missed = await run_in_threadpool(progress_after, store, int(last_event_id))
            for id, data in missed:
                yield progress_event(id, data)
                sent = id
        while True:
            event = await queue.get()
            if event.event == "progress" and event.id and int(event.id) <= sent:
                continue
            yield event
    finally:
        events.disconnect(queue)

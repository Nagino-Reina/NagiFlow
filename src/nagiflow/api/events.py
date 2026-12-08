"""The event stream: one connection per browser, fed by every operation."""

import asyncio
from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent

from nagiflow.api.problems import DEFAULT_RESPONSE


class EventSender:
    """Passes each event to every open connection. Nothing is kept for a
    connection that opens later."""

    def __init__(self) -> None:
        self._connections: set[asyncio.Queue[ServerSentEvent]] = set()

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    def send_changed(
        self, operation: str, resource: str, id: str | None = None
    ) -> None:
        self._send(
            ServerSentEvent(
                event="changed",
                data={"operation": operation, "resource": resource, "id": id},
            )
        )

    def _send(self, event: ServerSentEvent) -> None:
        for queue in self._connections:
            queue.put_nowait(event)

    async def follow(self) -> AsyncIterator[ServerSentEvent]:
        queue: asyncio.Queue[ServerSentEvent] = asyncio.Queue()
        self._connections.add(queue)
        try:
            while True:
                yield await queue.get()
        finally:
            self._connections.discard(queue)


def get_event_sender(request: Request) -> EventSender:
    sender: EventSender = request.app.state.event_sender
    return sender


Events = Annotated[EventSender, Depends(get_event_sender)]

router = APIRouter()


@router.get(
    "/api/events", response_class=EventSourceResponse, responses=DEFAULT_RESPONSE
)
async def follow_events(events: Events) -> AsyncIterator[Any]:
    # A proxy on the way may hold the answer back until its first bytes, and
    # the browser takes the connection as open only then.
    yield ServerSentEvent(comment="open")
    async for event in events.follow():
        yield event

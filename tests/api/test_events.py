import asyncio
import json
from typing import Any

from nagiflow.api.app import create_app
from nagiflow.api.events import EventSender


class Connection:
    """One request to the event stream, made at the ASGI level because the
    stream never ends and a test client waits for the end of an answer."""

    def __init__(self, app: Any) -> None:
        self.sent: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._received: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/api/events",
            "raw_path": b"/api/events",
            "query_string": b"",
            "root_path": "",
            "headers": [(b"host", b"127.0.0.1"), (b"accept", b"text/event-stream")],
            "client": ("127.0.0.1", 50000),
            "server": ("127.0.0.1", 8000),
        }
        self.task = asyncio.create_task(app(scope, self._received.get, self.sent.put))

    async def next_message(self) -> dict[str, Any]:
        return await asyncio.wait_for(self.sent.get(), timeout=5)

    async def close(self) -> None:
        await self._received.put({"type": "http.disconnect"})
        await asyncio.wait_for(self.task, timeout=5)


async def until(condition: Any) -> None:
    async with asyncio.timeout(5):
        while not condition():
            await asyncio.sleep(0.01)


def parse(message: dict[str, Any]) -> tuple[str, Any]:
    """An event with no id, as the browser reads it: its name and its data."""
    lines = message["body"].decode().split("\n")
    assert lines[2:] == ["", ""]
    assert lines[0].startswith("event: ")
    assert lines[1].startswith("data: ")
    return lines[0].removeprefix("event: "), json.loads(lines[1].removeprefix("data: "))


async def test_changed_notice_reaches_connections_and_a_closed_one_is_dropped() -> None:
    app = create_app(interface_folder=None)
    sender: EventSender = app.state.event_sender

    first = Connection(app)
    second = Connection(app)
    for connection in (first, second):
        start = await connection.next_message()
        assert start["type"] == "http.response.start"
        assert start["status"] == 200
        headers = dict(start["headers"])
        assert headers[b"content-type"].startswith(b"text/event-stream")
        # Sent at once, so that a proxy that waits for the first bytes passes
        # the answer on and the browser sees the connection open.
        assert (await connection.next_message())["body"] == b": open\n\n"
    await until(lambda: sender.connection_count == 2)

    sender.send_changed("create_project", "projects", "abc")
    sender.send_changed("purge_assets", "assets")
    for connection in (first, second):
        assert parse(await connection.next_message()) == (
            "changed",
            {"operation": "create_project", "resource": "projects", "id": "abc"},
        )
        assert parse(await connection.next_message()) == (
            "changed",
            {"operation": "purge_assets", "resource": "assets", "id": None},
        )

    await first.close()
    await until(lambda: sender.connection_count == 1)
    await second.close()
    await until(lambda: sender.connection_count == 0)


async def test_notice_sent_from_a_worker_thread_reaches_a_connection() -> None:
    app = create_app(interface_folder=None)
    sender: EventSender = app.state.event_sender
    sender.bind(asyncio.get_running_loop())

    connection = Connection(app)
    await connection.next_message()
    await connection.next_message()
    await until(lambda: sender.connection_count == 1)

    await asyncio.to_thread(sender.send_changed, "update_project", "projects", "abc")
    assert parse(await connection.next_message()) == (
        "changed",
        {"operation": "update_project", "resource": "projects", "id": "abc"},
    )
    await connection.close()

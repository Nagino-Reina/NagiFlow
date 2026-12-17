import asyncio
import json
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel
from starlette.testclient import TestClient

from nagiflow.api.app import create_app
from nagiflow.api.tasks import Scheduling
from nagiflow.api.working import Working
from nagiflow.operations.work import Work
from nagiflow.tasks import records
from nagiflow.tasks.constants import Timings

router = APIRouter()


class NewPlay(BaseModel):
    subtasks: list[dict[str, Any]]
    project_id: UUID | None = None


@router.post("/api/plays", status_code=202)
def start_play(work: Working, scheduler: Scheduling, body: NewPlay) -> dict[str, Any]:
    with work.change("start_play") as change:
        task = records.create_task(
            change,
            kind="play",
            summary={
                "resource": "plays",
                "items": [{"id": None, "name": body.subtasks[0]["name"]}],
                "count": 1,
            },
            subtasks=[records.NewSubtask(subtask) for subtask in body.subtasks],
            project_id=body.project_id,
        )
        id = str(task.id)
    scheduler.wake()
    return {"id": id}


@pytest.fixture
def app(data_folder: Path, play: Any) -> FastAPI:
    app = create_app(
        interface_folder=None, more_routers=[router], data_folder=data_folder
    )
    app.state.scheduler.timings = Timings(look_every=0.02, cancel_margin=0.05)
    app.state.scheduler.register("play", play.routine)
    return app


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app, base_url="http://127.0.0.1") as started:
        yield started


def until(condition: Callable[[], Any], timeout: float = 5) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "the condition did not come true"
        time.sleep(0.01)


def add(client: TestClient, *subtasks: str | dict[str, Any], **more: Any) -> str:
    body = {
        "subtasks": [
            {"name": subtask} if isinstance(subtask, str) else subtask
            for subtask in subtasks
        ]
    } | more
    answer = client.post("/api/plays", json=body)
    assert answer.status_code == 202
    return answer.json()["id"]


def task(client: TestClient, id: str) -> dict[str, Any]:
    answer = client.get(f"/api/tasks/{id}")
    assert answer.status_code == 200
    return answer.json()


def ended(client: TestClient, id: str, state: str) -> dict[str, Any]:
    until(lambda: task(client, id)["state"] in ("finished", "failed", "cancelled"))
    found = task(client, id)
    assert found["state"] == state
    return found


def pause(client: TestClient, paused: bool = True) -> None:
    answer = client.patch("/api/settings", json={"queue_paused": paused})
    assert answer.status_code == 200
    assert answer.json()["queue_paused"] is paused


def listed(client: TestClient, **query: Any) -> list[str]:
    answer = client.get("/api/tasks", params=query)
    assert answer.status_code == 200
    return [item["id"] for item in answer.json()["items"]]


def problem(answer: Any, status: int, code: str) -> None:
    assert answer.status_code == status
    assert answer.headers["content-type"] == "application/problem+json"
    assert answer.json()["code"] == code


def test_task_shows_its_progress_while_it_runs(client: TestClient, play: Any) -> None:
    project = client.post("/api/projects", json={"name": "The Long Road"}).json()
    id = add(client, "a", {"name": "b", "do": "block"}, "c", project_id=project["id"])
    until(lambda: play.running("b"))

    found = task(client, id)
    assert found["state"] == "running"
    assert (found["done"], found["failed"], found["total"]) == (1, 0, 3)
    assert found["project_name"] == "The Long Road"
    assert found["operation"] == "start_play"
    assert found["kind"] == "play"
    assert found["function"] is None and found["module_name"] is None
    assert found["waits_for"] is None and found["reason"] is None
    assert found["started_at"] is not None and found["ended_at"] is None
    assert found["placed_by_creator"] is False

    play.gate("b").set()
    found = ended(client, id, "finished")
    assert (found["done"], found["total"]) == (3, 3)

    subtasks = client.get(f"/api/tasks/{id}/subtasks").json()
    assert [item["ordinal"] for item in subtasks["items"]] == [1, 2, 3]
    assert all(item["state"] == "finished" for item in subtasks["items"])
    assert all(item["asset_id"] and item["error"] is None for item in subtasks["items"])
    assert "next_page_token" not in subtasks or subtasks["next_page_token"] is None


def test_tasks_of_every_project_are_in_one_list_in_the_order_they_are_taken(
    client: TestClient, play: Any
) -> None:
    first = client.post("/api/projects", json={"name": "First"}).json()["id"]
    second = client.post("/api/projects", json={"name": "Second"}).json()["id"]
    early = add(client, "early", project_id=first)
    ended(client, early, "finished")
    late = add(client, "late", project_id=second)
    ended(client, late, "finished")
    running = add(client, {"name": "r1", "do": "block"}, project_id=first)
    beside = add(client, {"name": "r2", "do": "block"})
    waiting = add(client, "w1", project_id=second)
    last = add(client, "w2", project_id=first)
    until(lambda: play.running("r1") and play.running("r2"))

    # The running, the waiting in their order, the ended with the latest first.
    assert listed(client) == [running, beside, waiting, last, late, early]
    names = {
        item["id"]: item["project_name"]
        for item in client.get("/api/tasks").json()["items"]
    }
    assert names == {
        early: "First",
        late: "Second",
        running: "First",
        beside: None,
        waiting: "Second",
        last: "First",
    }
    assert listed(client, project_id=second) == [waiting, late]
    assert listed(client, state="waiting") == [waiting, last]
    assert listed(client, state=["running", "finished"]) == [
        running,
        beside,
        late,
        early,
    ]

    page = client.get("/api/tasks", params={"page_size": 4}).json()
    assert [item["id"] for item in page["items"]] == [running, beside, waiting, last]
    rest = client.get(
        "/api/tasks", params={"page_size": 4, "page_token": page["next_page_token"]}
    ).json()
    assert [item["id"] for item in rest["items"]] == [late, early]
    assert rest.get("next_page_token") is None
    problem(
        client.get("/api/tasks", params={"page_token": "nonsense"}),
        422,
        "invalid_request",
    )
    problem(
        client.get("/api/tasks", params={"state": "paused"}), 422, "invalid_request"
    )
    for name in ("r1", "r2"):
        play.gate(name).set()
    ended(client, last, "finished")


def test_unknown_task_is_not_found(client: TestClient) -> None:
    unknown = "019b0a52-7c1e-7d3a-9f41-2b8e6c0d4a17"
    problem(client.get(f"/api/tasks/{unknown}"), 404, "task_not_found")
    problem(client.get(f"/api/tasks/{unknown}/subtasks"), 404, "task_not_found")
    for verb in ("cancel", "retry"):
        problem(client.post(f"/api/tasks/{unknown}/{verb}"), 404, "task_not_found")
    problem(
        client.post(f"/api/tasks/{unknown}/move", json={"to": "first"}),
        404,
        "task_not_found",
    )
    problem(
        client.post("/api/tasks/clear", json={"ids": [unknown]}), 404, "task_not_found"
    )


def test_cancel_a_waiting_and_a_running_task(client: TestClient, play: Any) -> None:
    pause(client)
    waiting = add(client, "a", "b")
    answer = client.post(f"/api/tasks/{waiting}/cancel")
    assert answer.status_code == 200
    # A waiting task is cancelled in the answer.
    assert answer.json()["state"] == "cancelled"
    assert answer.json()["ended_at"] is not None
    problem(client.post(f"/api/tasks/{waiting}/cancel"), 409, "task_ended")

    pause(client, False)
    running = add(client, "c", {"name": "d", "do": "block"}, "e")
    until(lambda: play.running("d"))
    answer = client.post(f"/api/tasks/{running}/cancel")
    assert answer.status_code == 200
    assert answer.json()["state"] in ("running", "cancelled")
    found = ended(client, running, "cancelled")
    assert (found["done"], found["failed"], found["total"]) == (1, 0, 3)
    states = [
        item["state"]
        for item in client.get(f"/api/tasks/{running}/subtasks").json()["items"]
    ]
    assert states == ["finished", "cancelled", "cancelled"]
    assert play.ran == ["c", "d"]

    # Each cancellation is in the record of actions.
    actions = client.get("/api/actions", params={"outside_projects": True}).json()
    cancels = [a for a in actions["items"] if a["operation"] == "cancel_task"]
    assert [a["summary"]["items"][0]["name"] for a in cancels] == ["c", "a"]
    assert all(a["origin"] == "screen" and not a["can_undo"] for a in cancels)


def test_retry_runs_only_what_failed(client: TestClient, play: Any) -> None:
    play.failing.add("b")
    id = add(client, "a", "b", "c")
    found = ended(client, id, "failed")
    assert (found["done"], found["failed"], found["total"]) == (2, 1, 3)
    failed = client.get(f"/api/tasks/{id}/subtasks", params={"state": "failed"}).json()
    assert [item["ordinal"] for item in failed["items"]] == [2]
    assert failed["items"][0]["error"] == {
        "code": "bad_input",
        "message": "b cannot be done",
    }

    play.failing.clear()
    answer = client.post(f"/api/tasks/{id}/retry")
    assert answer.status_code == 200
    assert answer.json()["state"] in ("waiting", "running", "finished")
    found = ended(client, id, "finished")
    assert (found["done"], found["failed"]) == (3, 0)
    assert play.ran == ["a", "b", "c", "b"]

    problem(client.post(f"/api/tasks/{id}/retry"), 409, "task_nothing_to_retry")
    blocked = add(client, {"name": "d", "do": "block"})
    until(lambda: play.running("d"))
    problem(client.post(f"/api/tasks/{blocked}/retry"), 409, "task_not_ended")
    play.gate("d").set()
    ended(client, blocked, "finished")


def test_subtasks_are_read_a_page_at_a_time(client: TestClient) -> None:
    id = add(client, *"abcde")
    ended(client, id, "finished")
    page = client.get(f"/api/tasks/{id}/subtasks", params={"page_size": 2}).json()
    assert [item["ordinal"] for item in page["items"]] == [1, 2]
    page = client.get(
        f"/api/tasks/{id}/subtasks",
        params={"page_size": 2, "page_token": page["next_page_token"]},
    ).json()
    assert [item["ordinal"] for item in page["items"]] == [3, 4]
    page = client.get(
        f"/api/tasks/{id}/subtasks",
        params={"page_size": 2, "page_token": page["next_page_token"]},
    ).json()
    assert [item["ordinal"] for item in page["items"]] == [5]
    assert page.get("next_page_token") is None


def test_moved_task_changes_which_waiting_task_runs_next(
    client: TestClient, play: Any
) -> None:
    pause(client)
    a, b, c, d = (add(client, name) for name in "abcd")
    assert listed(client) == [a, b, c, d]

    moved = client.post(f"/api/tasks/{d}/move", json={"to": "first"})
    assert moved.status_code == 200
    assert moved.json()["placed_by_creator"] is True
    assert listed(client) == [d, a, b, c]
    assert client.post(f"/api/tasks/{b}/move", json={"to": "up"}).status_code == 200
    assert listed(client) == [d, b, a, c]
    assert client.post(f"/api/tasks/{d}/move", json={"to": "down"}).status_code == 200
    assert listed(client) == [b, d, a, c]

    # At an end nothing changes.
    top = client.post(f"/api/tasks/{b}/move", json={"to": "up"}).json()
    assert listed(client) == [b, d, a, c]
    bottom = client.post(f"/api/tasks/{c}/move", json={"to": "down"}).json()
    assert bottom["placed_by_creator"] is False
    assert top["position"] == task(client, b)["position"]
    assert [task(client, id)["placed_by_creator"] for id in (a, b, c, d)] == [
        False,
        True,
        False,
        True,
    ]
    problem(
        client.post(f"/api/tasks/{a}/move", json={"to": "last"}), 422, "invalid_request"
    )

    pause(client, False)
    for id in (a, b, c, d):
        ended(client, id, "finished")
    # Two run at a time, taken in the order of the list.
    assert sorted(play.ran[:2]) == ["b", "d"]
    assert sorted(play.ran[2:]) == ["a", "c"]
    problem(
        client.post(f"/api/tasks/{a}/move", json={"to": "first"}),
        409,
        "task_not_waiting",
    )


def test_clear_takes_ended_tasks_out_of_the_list(client: TestClient, play: Any) -> None:
    finished = add(client, "a")
    ended(client, finished, "finished")
    failed = add(client, {"name": "b", "do": "fail"})
    ended(client, failed, "failed")
    pause(client)
    waiting = add(client, "c")
    cancelled = add(client, "d")
    client.post(f"/api/tasks/{cancelled}/cancel")

    problem(
        client.post("/api/tasks/clear", json={"ids": [finished, waiting]}),
        409,
        "task_not_ended",
    )
    for body in ({}, {"ended": False}, {"ids": [finished], "ended": True}):
        problem(client.post("/api/tasks/clear", json=body), 422, "invalid_request")
    assert listed(client) == [waiting, cancelled, failed, finished]

    answer = client.post("/api/tasks/clear", json={"ended": True})
    assert answer.status_code == 200
    assert answer.json() == {"cleared": 2}
    # A failed task stays until it is cleared by itself.
    assert listed(client) == [waiting, failed]
    assert client.post("/api/tasks/clear", json={"ended": True}).json() == {
        "cleared": 0
    }
    answer = client.post("/api/tasks/clear", json={"ids": [failed, finished]})
    assert answer.json() == {"cleared": 1}
    assert listed(client) == [waiting]

    # Nothing a cleared task produced is removed, and it can still be read.
    found = task(client, finished)
    assert found["cleared_at"] is not None
    asset = client.get(f"/api/tasks/{finished}/subtasks").json()["items"][0]["asset_id"]
    assert client.get(f"/api/assets/{asset}").status_code == 200


def test_settings_of_the_queue(client: TestClient) -> None:
    settings = client.get("/api/settings").json()
    assert settings["queue_paused"] is False
    assert settings["idle_module_minutes"] == 10
    assert settings["removal_period_days"] == 30

    changed = client.patch(
        "/api/settings", json={"queue_paused": True, "idle_module_minutes": None}
    ).json()
    assert changed["queue_paused"] is True
    assert changed["idle_module_minutes"] is None
    assert changed["removal_period_days"] == 30
    assert (
        client.patch("/api/settings", json={"idle_module_minutes": 3}).json()[
            "idle_module_minutes"
        ]
        == 3
    )
    # A change that names other settings leaves the pause as it is.
    assert client.get("/api/settings").json()["queue_paused"] is True
    for body in ({"queue_paused": None}, {"idle_module_minutes": 0}):
        problem(client.patch("/api/settings", json=body), 422, "invalid_request")


def test_paused_queue_starts_no_task_also_after_a_restart(
    app: FastAPI, play: Any
) -> None:
    with TestClient(app, base_url="http://127.0.0.1") as client:
        pause(client)
        id = add(client, "a")
        until(lambda: task(client, id)["waits_for"] == "queue_paused")
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert client.get("/api/settings").json()["queue_paused"] is True
        until(lambda: task(client, id)["waits_for"] == "queue_paused")
        time.sleep(0.2)
        assert task(client, id)["state"] == "waiting"
        assert play.ran == []
        pause(client, False)
        found = ended(client, id, "finished")
        assert found["waits_for"] is None


def test_task_continues_after_the_backend_starts_again(app: FastAPI, play: Any) -> None:
    with TestClient(app, base_url="http://127.0.0.1") as client:
        id = add(client, "a", {"name": "b", "do": "block"}, "c")
        until(lambda: play.running("b"))
    play.gate("b").set()
    with TestClient(app, base_url="http://127.0.0.1") as client:
        ended(client, id, "finished")
        subtasks = client.get(f"/api/tasks/{id}/subtasks").json()["items"]
        assert [item["attempts"] for item in subtasks] == [1, 2, 1]
    assert play.ran == ["a", "b", "b", "c"]


def test_deleting_for_good_takes_a_project_s_tasks_and_frees_a_result(
    client: TestClient, play: Any
) -> None:
    project = client.post("/api/projects", json={"name": "A book"}).json()["id"]
    inside = add(client, "a", project_id=project)
    outside = add(client, "b")
    ended(client, inside, "finished")
    ended(client, outside, "finished")
    result = client.get(f"/api/tasks/{outside}/subtasks").json()["items"][0]["asset_id"]

    assert client.delete(f"/api/projects/{project}").status_code == 204
    assert client.delete(f"/api/assets/{result}").status_code == 204
    purged = client.post("/api/removed-items/purge", json={"all": True})
    assert purged.status_code == 200
    problem(client.get(f"/api/tasks/{inside}"), 404, "task_not_found")
    subtask = client.get(f"/api/tasks/{outside}/subtasks").json()["items"][0]
    assert subtask["state"] == "finished" and subtask["asset_id"] is None


class Connection:
    """One request to the event stream, made at the ASGI level because the
    stream never ends and a test client waits for the end of an answer."""

    def __init__(self, app: Any, last_event_id: str | None = None) -> None:
        self.sent: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._received: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        headers = [(b"host", b"127.0.0.1"), (b"accept", b"text/event-stream")]
        if last_event_id is not None:
            headers.append((b"last-event-id", last_event_id.encode()))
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
            "headers": headers,
            "client": ("127.0.0.1", 50000),
            "server": ("127.0.0.1", 8000),
        }
        self.task = asyncio.create_task(app(scope, self._received.get, self.sent.put))

    async def opened(self) -> None:
        start = await asyncio.wait_for(self.sent.get(), timeout=5)
        assert start["status"] == 200
        assert (await asyncio.wait_for(self.sent.get(), timeout=5))[
            "body"
        ] == b": open\n\n"

    async def progress(self) -> tuple[int, dict[str, Any]]:
        """The next progress event: its identifier and its data."""
        while True:
            message = await asyncio.wait_for(self.sent.get(), timeout=5)
            fields = dict(
                line.split(": ", 1)
                for line in message["body"].decode().split("\n")
                if ": " in line
            )
            if fields.get("event") == "progress":
                return int(fields["id"]), json.loads(fields["data"])

    async def close(self) -> None:
        await self._received.put({"type": "http.disconnect"})
        await asyncio.wait_for(self.task, timeout=5)


async def test_stream_continues_after_the_last_event_a_browser_received(
    app: FastAPI, play: Any
) -> None:
    async with app.router.lifespan_context(app):
        store = app.state.store
        sender = app.state.event_sender

        def start(*names: str) -> str:
            with Work(store, sender) as work, work.change("start_play") as change:
                created = records.create_task(
                    change,
                    kind="play",
                    summary={"resource": "plays", "items": [], "count": 0},
                    subtasks=[records.NewSubtask({"name": name}) for name in names],
                )
                return str(created.id)

        live = Connection(app)
        await live.opened()
        first = await asyncio.to_thread(start, "a", "b")
        app.state.scheduler.wake()
        seen = [await live.progress() for _ in range(5)]
        assert [id for id, _ in seen] == [1, 2, 3, 4, 5]
        assert [data["payload"]["state"] for _, data in seen] == [
            "waiting",
            "running",
            "running",
            "running",
            "finished",
        ]
        assert all(data["task_id"] == first for _, data in seen)
        assert all(data["kind"] == "task" for _, data in seen)
        assert seen[2][1]["subtask_id"] is not None
        assert seen[2][1]["payload"] == {
            "state": "running",
            "done": 1,
            "failed": 0,
            "total": 2,
            "reason": None,
        }
        await live.close()

        # A browser that reconnects names the last event it received and
        # is sent the rows after it, then what follows, each once.
        again = Connection(app, last_event_id="2")
        await again.opened()
        missed = [await again.progress() for _ in range(3)]
        assert missed == seen[2:]
        second = await asyncio.to_thread(start, "c")
        app.state.scheduler.wake()
        following = [await again.progress() for _ in range(4)]
        assert [id for id, _ in following] == [6, 7, 8, 9]
        assert all(data["task_id"] == second for _, data in following)
        await again.close()

        # A connection without the header receives only what follows.
        fresh = Connection(app)
        await fresh.opened()
        await asyncio.to_thread(start, "d")
        assert (await fresh.progress())[0] == 10
        await fresh.close()

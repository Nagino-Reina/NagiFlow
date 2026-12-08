from pathlib import Path
from typing import Any

import pytest
from fastapi import APIRouter
from sqlalchemy import select
from starlette.testclient import TestClient

from nagiflow.api.app import create_app
from nagiflow.api.export_openapi import describe
from nagiflow.api.problems import ProblemError
from nagiflow.api.working import Working
from nagiflow.operations.nature import NATURE_MEMBER, Nature
from nagiflow.operations.paging import decode_page_token, encode_page_token
from nagiflow.store.tables import Action, Project

router = APIRouter()


@router.post("/api/things")
def create_thing(work: Working) -> dict[str, Any]:
    with work.change("create_thing") as change:
        project = Project(name="A thing", kind="audiobook")
        change.session.add(project)
        change.session.flush()
        change.record("things", [(project.id, project.name)])
        change.notify("things", project.id)
        return {"id": str(project.id)}


@router.get("/api/things")
def list_things(work: Working) -> list[dict[str, Any]]:
    return [
        {"operation": action.operation, "origin": action.origin} | action.summary
        for action in work.session.scalars(select(Action))
    ]


class Sent:
    def __init__(self) -> None:
        self.notices: list[tuple[str, str, str | None]] = []

    def bind(self, loop: object) -> None:
        pass

    def send_changed(
        self, operation: str, resource: str, id: str | None = None
    ) -> None:
        self.notices.append((operation, resource, id))


def test_change_is_committed_recorded_and_announced(data_folder: Path) -> None:
    app = create_app(
        interface_folder=None, more_routers=[router], data_folder=data_folder
    )
    sent = Sent()
    app.state.event_sender = sent
    with TestClient(app, base_url="http://127.0.0.1") as client:
        created = client.post("/api/things").json()["id"]
        assert client.get("/api/things").json() == [
            {
                "operation": "create_thing",
                "origin": "screen",
                "resource": "things",
                "items": [{"id": created, "name": "A thing"}],
                "count": 1,
            }
        ]
    assert sorted(sent.notices) == [
        ("create_thing", "actions", None),
        ("create_thing", "things", created),
    ]

    # What was written is there after the backend starts again.
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert len(client.get("/api/things").json()) == 1


def test_every_operation_declares_its_nature() -> None:
    for path, methods in describe()["paths"].items():
        for method, operation in methods.items():
            assert operation.get(NATURE_MEMBER) in set(Nature), (method, path)


def test_page_token_names_a_position_and_a_foreign_one_is_refused() -> None:
    token = encode_page_token(["Name", "019b0a52"])
    assert decode_page_token(token, 2) == ["Name", "019b0a52"]
    for wrong in ("", "not a token", encode_page_token(["only one"])):
        with pytest.raises(ProblemError) as raised:
            decode_page_token(wrong, 2)
        assert raised.value.problem.status == 422

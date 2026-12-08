from typing import Any
from uuid import uuid7

from fastapi import FastAPI
from starlette.testclient import TestClient

Client = TestClient


def create(client: Client, path: str, **body: Any) -> dict[str, Any]:
    answer = client.post(path, json=body)
    assert answer.status_code == 201, answer.text
    return answer.json()


def undo_state(client: Client, project_id: str | None = None) -> dict[str, Any]:
    params = {} if project_id is None else {"project_id": project_id}
    return client.get("/api/undo-state", params=params).json()


def undo(client: Client) -> dict[str, Any]:
    action = undo_state(client)["undo"]
    answer = client.post(f"/api/actions/{action['id']}/undo")
    assert answer.status_code == 200, answer.text
    return answer.json()


def redo(client: Client) -> dict[str, Any]:
    action = undo_state(client)["redo"]
    answer = client.post(f"/api/actions/{action['id']}/redo")
    assert answer.status_code == 200, answer.text
    return answer.json()


def names(client: Client, path: str, **params: Any) -> list[str]:
    return [item["name"] for item in client.get(path, params=params).json()["items"]]


def test_project_is_created_listed_renamed_removed_and_restored(
    client: Client,
) -> None:
    first = create(client, "/api/projects", name="  The Long Road ")
    assert first["name"] == "The Long Road"
    assert first["kind"] == "audiobook"
    assert first["created_at"].endswith("Z")
    assert first["removed_at"] is None and first["deletes_at"] is None
    assert len(first["id"]) == 36
    create(client, "/api/projects", name="Short Tales")
    create(client, "/api/projects", name="100% done_")

    assert names(client, "/api/projects") == [
        "100% done_",
        "Short Tales",
        "The Long Road",
    ]
    assert names(client, "/api/projects", order_by="name") == [
        "100% done_",
        "Short Tales",
        "The Long Road",
    ]
    assert names(client, "/api/projects", q="long") == ["The Long Road"]
    # The wildcards of the search are matched as themselves.
    assert names(client, "/api/projects", q="%") == ["100% done_"]
    assert names(client, "/api/projects", q="_") == ["100% done_"]

    renamed = client.patch(f"/api/projects/{first['id']}", json={"name": "The Road"})
    assert renamed.json()["name"] == "The Road"

    assert client.delete(f"/api/projects/{first['id']}").status_code == 204
    assert "The Road" not in names(client, "/api/projects")
    removed = client.get(f"/api/projects/{first['id']}").json()
    assert removed["removed_at"] is not None
    assert removed["deletes_at"] > removed["removed_at"]
    listed = client.get("/api/removed-items").json()
    assert [
        (item["resource"], item["name"], item["asks"]) for item in listed["items"]
    ] == [("projects", "The Road", True)]

    for refused in (
        client.patch(f"/api/projects/{first['id']}", json={"name": "x"}),
        client.delete(f"/api/projects/{first['id']}"),
    ):
        assert refused.status_code == 409
        assert refused.json()["code"] == "project_removed"

    assert client.post(f"/api/projects/{first['id']}/restore").status_code == 200
    again = client.post(f"/api/projects/{first['id']}/restore")
    assert (again.status_code, again.json()["code"]) == (409, "project_not_removed")
    assert client.get("/api/removed-items").json()["items"] == []


def test_what_does_not_exist_or_is_not_valid_is_refused(client: Client) -> None:
    missing = uuid7()
    for answer in (
        client.get(f"/api/projects/{missing}"),
        client.patch(f"/api/projects/{missing}", json={"name": "x"}),
        client.delete(f"/api/projects/{missing}"),
        client.post(f"/api/projects/{missing}/restore"),
    ):
        assert (answer.status_code, answer.json()["code"]) == (404, "project_not_found")
    assert client.get(f"/api/characters/{missing}").json()["code"] == (
        "character_not_found"
    )
    assert client.delete(f"/api/groups/{missing}").json()["code"] == "group_not_found"
    assert client.post("/api/actions/999/undo").json()["code"] == "action_not_found"

    for body in ({"name": "   "}, {}, {"name": "x", "kind": "film"}):
        assert client.post("/api/projects", json=body).status_code == 422
    project = create(client, "/api/projects", name="A")
    assert (
        client.patch(f"/api/projects/{project['id']}", json={"name": None}).status_code
        == 422
    )
    unknown_group = client.patch(
        f"/api/projects/{project['id']}", json={"group_ids": [str(missing)]}
    )
    assert unknown_group.json()["code"] == "group_not_found"
    assert client.get("/api/projects", params={"order_by": "size"}).status_code == 422


def test_groups_hold_projects_and_a_name_is_used_once(client: Client) -> None:
    group = create(client, "/api/groups", name="Client A")
    other = create(client, "/api/groups", name="Drafts")
    taken = client.post("/api/groups", json={"name": "Client A"})
    assert (taken.status_code, taken.json()["code"]) == (409, "group_name_taken")
    taken = client.patch(f"/api/groups/{other['id']}", json={"name": "Client A"})
    assert (taken.status_code, taken.json()["code"]) == (409, "group_name_taken")

    project = create(client, "/api/projects", name="A", group_ids=[group["id"]])
    create(client, "/api/projects", name="B")
    assert project["group_ids"] == [group["id"]]
    assert names(client, "/api/projects", group_id=group["id"]) == ["A"]
    counts = {
        g["name"]: g["project_count"] for g in client.get("/api/groups").json()["items"]
    }
    assert counts == {"Client A": 1, "Drafts": 0}

    client.patch(
        f"/api/projects/{project['id']}",
        json={"group_ids": [group["id"], other["id"]]},
    )
    assert client.delete(f"/api/groups/{group['id']}").status_code == 204
    assert client.get(f"/api/projects/{project['id']}").json()["group_ids"] == [
        other["id"]
    ]


def test_each_edit_is_undone_and_redone(client: Client) -> None:
    group = create(client, "/api/groups", name="Client A")
    project = create(client, "/api/projects", name="A")
    character = create(client, "/api/characters", name="Mira")
    address = f"/api/projects/{project['id']}"

    def state() -> dict[str, Any]:
        return {
            "project": client.get(address).json(),
            "character": client.get(f"/api/characters/{character['id']}").json(),
            "groups": client.get("/api/groups").json(),
        }

    edits = [
        lambda: client.patch(address, json={"name": "B"}),
        lambda: client.patch(address, json={"group_ids": [group["id"]]}),
        lambda: client.delete(address),
        lambda: client.post(f"{address}/restore"),
        lambda: client.patch(f"/api/characters/{character['id']}", json={"name": "Mi"}),
        lambda: client.delete(f"/api/characters/{character['id']}"),
        lambda: client.post(f"/api/characters/{character['id']}/restore"),
        lambda: client.patch(f"/api/groups/{group['id']}", json={"name": "Client B"}),
        lambda: client.post("/api/groups", json={"name": "Drafts"}),
        # Deleting a group takes its members out, and undo puts them back.
        lambda: client.delete(f"/api/groups/{group['id']}"),
    ]
    for edit in edits:
        before = state()
        assert edit().status_code < 300
        after = state()
        assert after != before
        assert undo(client)["skipped"] == []
        assert state() == before
        assert redo(client)["skipped"] == []
        assert state() == after

    # Creating a project is taken back by removing it, not by undo.
    create(client, "/api/projects", name="C")
    assert undo_state(client)["undo"]["operation"] == "delete_group"


def test_several_steps_back_and_a_new_edit_ends_redoing(client: Client) -> None:
    project = create(client, "/api/projects", name="1")
    address = f"/api/projects/{project['id']}"
    for name in ("2", "3", "4"):
        client.patch(address, json={"name": name})
    assert undo_state(client)["redo"] is None

    undo(client)
    undo(client)
    assert client.get(address).json()["name"] == "2"
    redo(client)
    assert client.get(address).json()["name"] == "3"

    client.patch(address, json={"name": "5"})
    assert undo_state(client)["redo"] is None
    undo(client)
    assert client.get(address).json()["name"] == "3"
    undo(client)
    undo(client)
    assert client.get(address).json()["name"] == "1"
    assert undo_state(client)["undo"] is None


def test_action_that_is_not_the_next_step_is_refused(client: Client) -> None:
    project = create(client, "/api/projects", name="1")
    address = f"/api/projects/{project['id']}"
    client.patch(address, json={"name": "2"})
    older = undo_state(client)["undo"]
    client.patch(address, json={"name": "3"})

    refused = client.post(f"/api/actions/{older['id']}/undo")
    assert (refused.status_code, refused.json()["code"]) == (409, "action_not_next")
    refused = client.post(f"/api/actions/{older['id']}/redo")
    assert (refused.status_code, refused.json()["code"]) == (409, "action_not_next")
    assert client.get(address).json()["name"] == "3"

    # Two tabs undo the same step: the second is refused.
    newest = undo_state(client)["undo"]
    assert client.post(f"/api/actions/{newest['id']}/undo").status_code == 200
    assert client.post(f"/api/actions/{newest['id']}/undo").status_code == 409


def test_lines_of_undo_do_not_affect_each_other(client: Client) -> None:
    first = create(client, "/api/projects", name="A")
    client.patch(f"/api/projects/{first['id']}", json={"name": "B"})
    assert undo_state(client)["undo"]["operation"] == "update_project"
    # A project's own record is outside every project, so its line is empty.
    assert undo_state(client, first["id"]) == {"undo": None, "redo": None}

    listed = client.get("/api/actions", params={"outside_projects": True}).json()
    assert [action["operation"] for action in listed["items"]] == [
        "update_project",
        "create_project",
    ]
    assert [action["can_undo"] for action in listed["items"]] == [True, False]
    assert listed["items"][0]["origin"] == "screen"
    assert listed["items"][0]["summary"] == {
        "resource": "projects",
        "items": [{"id": first["id"], "name": "B"}],
        "count": 1,
    }
    assert client.get("/api/actions", params={"project_id": first["id"]}).json() == {
        "items": [],
        "next_page_token": None,
    }


def test_actions_are_read_a_page_at_a_time(client: Client) -> None:
    project = create(client, "/api/projects", name="0")
    for number in range(1, 6):
        client.patch(f"/api/projects/{project['id']}", json={"name": str(number)})
    seen = []
    token = None
    while True:
        params = {"page_size": 4} | ({"page_token": token} if token else {})
        page = client.get("/api/actions", params=params).json()
        seen += [action["id"] for action in page["items"]]
        token = page["next_page_token"]
        if token is None:
            break
    assert seen == sorted(seen, reverse=True)
    assert len(seen) == len(set(seen)) == 6
    assert client.get("/api/actions", params={"page_token": "x"}).status_code == 422


def test_undo_works_after_the_backend_starts_again(app: FastAPI) -> None:
    with TestClient(app, base_url="http://127.0.0.1") as client:
        project = create(client, "/api/projects", name="A")
        client.patch(f"/api/projects/{project['id']}", json={"name": "B"})
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert undo(client)["undone"] is True
        assert client.get(f"/api/projects/{project['id']}").json()["name"] == "A"
        assert redo(client)["undone"] is False


def test_period_setting_moves_the_date_of_deletion(client: Client) -> None:
    assert client.get("/api/settings").json() == {
        "removal_period_days": 30,
        "warnings": [],
    }
    project = create(client, "/api/projects", name="A")
    client.delete(f"/api/projects/{project['id']}")

    def item() -> dict[str, Any]:
        return client.get("/api/removed-items").json()["items"][0]

    with_30 = item()["deletes_at"]
    assert (
        client.patch("/api/settings", json={"removal_period_days": 7}).json()[
            "removal_period_days"
        ]
        == 7
    )
    assert item()["deletes_at"] < with_30
    client.patch("/api/settings", json={"removal_period_days": None})
    assert item()["deletes_at"] is None
    assert client.get("/api/settings").json()["removal_period_days"] is None
    assert (
        client.patch("/api/settings", json={"removal_period_days": 0}).status_code
        == 422
    )
    # A change of a setting is recorded and not offered to undo.
    assert undo_state(client)["undo"]["operation"] == "delete_project"

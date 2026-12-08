import hashlib
import io
import os
import time
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid7

import pytest
from fastapi import FastAPI
from sqlalchemy import select, update
from starlette.testclient import TestClient

from nagiflow.operations import assets as asset_operations
from nagiflow.operations.housekeeping import run_checks
from nagiflow.operations.work import Work
from nagiflow.store import files, tables
from nagiflow.store.startup import Store

Client = TestClient
SOUND = b"RIFF" + bytes(range(256)) * 40


def create(client: Client, path: str, **body: Any) -> dict[str, Any]:
    answer = client.post(path, json=body)
    assert answer.status_code == 201, answer.text
    return answer.json()


def upload(client: Client, data: bytes) -> dict[str, Any]:
    answer = client.post("/api/uploads", content=data)
    assert answer.status_code == 201, answer.text
    return answer.json()


def add(
    client: Client, name: str, data: bytes = SOUND, **fields: Any
) -> dict[str, Any]:
    """An asset from a file, global unless a scope is given."""
    sent = upload(client, data)
    body = {
        "name": name,
        "kind": "audio",
        "scope": "global",
        "upload": {"id": sent["id"], "file_name": f"{name}.WAV"},
    } | fields
    return create(client, "/api/assets", **body)


def in_project(project: dict[str, Any]) -> dict[str, Any]:
    return {"scope": "project", "project_id": project["id"]}


def names(client: Client, **params: Any) -> list[str]:
    answer = client.get("/api/assets", params=params)
    assert answer.status_code == 200, answer.text
    return [item["name"] for item in answer.json()["items"]]


def location(asset: dict[str, Any]) -> str:
    month = asset["created_at"][:7]
    name = asset["id"] + (f".{asset['extension']}" if asset["extension"] else "")
    return f"assets/{month}/{name}"


def store_of(client: Client) -> Store:
    return client.app.state.store  # type: ignore[attr-defined,no-any-return]


def link(client: Client, made: dict[str, Any], source: dict[str, Any]) -> None:
    """Records that one asset was made from another, as a generation will."""
    with Work(store_of(client)) as work, work.change("test") as change:
        change.session.add(
            tables.AssetSourceLink(
                asset_id=UUID(made["id"]),
                source_asset_id=UUID(source["id"]),
                role="reference",
            )
        )


def undo(client: Client, project_id: str | None = None) -> dict[str, Any]:
    params = {} if project_id is None else {"project_id": project_id}
    action = client.get("/api/undo-state", params=params).json()["undo"]
    answer = client.post(f"/api/actions/{action['id']}/undo")
    assert answer.status_code == 200, answer.text
    return answer.json()


def redo(client: Client, project_id: str | None = None) -> dict[str, Any]:
    params = {} if project_id is None else {"project_id": project_id}
    action = client.get("/api/undo-state", params=params).json()["redo"]
    answer = client.post(f"/api/actions/{action['id']}/redo")
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_file_becomes_an_asset_and_is_read_back(
    client: Client, data_folder: Path
) -> None:
    sent = upload(client, SOUND)
    assert sent["size"] == len(SOUND)
    assert sent["sha256"] == hashlib.sha256(SOUND).hexdigest()
    assert (data_folder / "uploads" / sent["id"]).read_bytes() == SOUND

    asset = create(
        client,
        "/api/assets",
        name="interview-01",
        kind="audio",
        scope="global",
        upload={"id": sent["id"], "file_name": "Interview 01.WAV"},
        tags=["raw", "raw", "2026"],
    )
    assert asset["held_as"] == "file"
    assert asset["extension"] == "wav"
    assert (asset["size"], asset["sha256"]) == (sent["size"], sent["sha256"])
    assert asset["tags"] == ["2026", "raw"]
    assert asset["licence"] is None and asset["source"] is None
    assert asset["missing"] is False
    assert "path" not in asset
    assert (data_folder / location(asset)).read_bytes() == SOUND
    assert list((data_folder / "uploads").iterdir()) == []

    content = client.get(f"/api/assets/{asset['id']}/content")
    assert content.content == SOUND
    assert content.headers["content-type"] in ("audio/x-wav", "audio/wav")
    assert content.headers["cache-control"] == "max-age=31536000, immutable"
    assert "content-disposition" not in content.headers
    part = client.get(
        f"/api/assets/{asset['id']}/content", headers={"range": "bytes=4-9"}
    )
    assert (part.status_code, part.content) == (206, SOUND[4:10])
    saved = client.get(f"/api/assets/{asset['id']}/content", params={"download": 1})
    assert "interview-01.wav" in saved.headers["content-disposition"]

    # An upload is taken once.
    again = client.post(
        "/api/assets",
        json={
            "name": "x",
            "kind": "audio",
            "scope": "global",
            "upload": {"id": sent["id"], "file_name": "x.wav"},
        },
    )
    assert (again.status_code, again.json()["code"]) == (404, "upload_not_found")

    given_up = upload(client, b"abc")
    assert client.delete(f"/api/uploads/{given_up['id']}").status_code == 204
    assert list((data_folder / "uploads").iterdir()) == []
    assert client.delete(f"/api/uploads/{given_up['id']}").json()["code"] == (
        "upload_not_found"
    )


def test_model_of_several_files_is_one_folder(
    client: Client, data_folder: Path
) -> None:
    formats = client.get("/api/model-formats").json()["items"]
    assert [file["name"] for file in formats[0]["files"]] == ["gpt.ckpt", "sovits.pth"]
    gpt = upload(client, b"gpt weights")
    sovits = upload(client, b"sovits weights")
    body = {
        "name": "Mira's voice",
        "kind": "model",
        "scope": "global",
        "format": "gpt-sovits-v2",
        "files": [{"name": "gpt.ckpt", "upload_id": gpt["id"]}],
    }
    refused = client.post("/api/assets", json=body)
    assert (refused.status_code, refused.json()["code"]) == (
        422,
        "model_files_mismatch",
    )
    assert "sovits.pth" in refused.json()["detail"]
    assert len(list((data_folder / "uploads").iterdir())) == 2

    body["files"].append({"name": "sovits.pth", "upload_id": sovits["id"]})
    model = create(client, "/api/assets", **body)
    assert (model["held_as"], model["format"], model["extension"]) == (
        "folder",
        "gpt-sovits-v2",
        None,
    )
    folder = data_folder / location(model)
    assert sorted(path.name for path in folder.iterdir()) == ["gpt.ckpt", "sovits.pth"]
    listing = f"{gpt['sha256']}  gpt.ckpt\n{sovits['sha256']}  sovits.pth\n".encode()
    assert model["sha256"] == hashlib.sha256(listing).hexdigest()
    assert model["size"] == len(b"gpt weights") + len(b"sovits weights")

    archive = client.get(f"/api/assets/{model['id']}/content")
    assert archive.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(archive.content)) as read:
        assert read.testzip() is None
        assert read.read("gpt.ckpt") == b"gpt weights"
        assert read.read("sovits.pth") == b"sovits weights"
        assert {info.compress_type for info in read.infolist()} == {zipfile.ZIP_STORED}


def test_upload_larger_than_the_free_space_is_refused(
    client: Client, data_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(files, "free_space", lambda folder: 10)
    refused = client.post("/api/uploads", content=b"x" * 100)
    assert (refused.status_code, refused.json()["code"]) == (
        507,
        "insufficient_storage",
    )
    assert list((data_folder / "uploads").iterdir()) == []


def test_request_that_is_not_consistent_is_refused(client: Client) -> None:
    sent = upload(client, SOUND)
    taken = {"id": sent["id"], "file_name": "a.wav"}
    base = {"name": "a", "kind": "audio", "scope": "global", "upload": taken}
    for body in (
        base | {"scope": "project"},
        base | {"project_id": str(uuid7())},
        base | {"upload": None},
        base | {"format": "gpt-sovits-v2", "files": []},
        base | {"name": " "},
    ):
        assert client.post("/api/assets", json=body).status_code == 422
    missing = client.post(
        "/api/assets", json=base | {"scope": "project", "project_id": str(uuid7())}
    )
    assert missing.json()["code"] == "project_not_found"
    missing = client.post("/api/assets", json=base | {"licence_id": str(uuid7())})
    assert missing.json()["code"] == "licence_not_found"
    # Nothing was taken by the refused requests.
    assert create(client, "/api/assets", **base)["name"] == "a"


def test_list_is_filtered_ordered_and_read_a_page_at_a_time(client: Client) -> None:
    project = create(client, "/api/projects", name="P")
    other = create(client, "/api/projects", name="Q")
    character = create(client, "/api/characters", name="Mira")
    group = create(client, "/api/groups", name="G")
    add(client, "b-global", tags=["x"])
    add(client, "a-project", **in_project(project), tags=["x", "y"])
    add(client, "c-project", **in_project(project), kind="text")
    add(client, "100%_done", **in_project(other), group_ids=[group["id"]])
    add(client, "voice", scope="character", character_id=character["id"])
    removed = add(client, "removed", **in_project(project))
    client.delete(f"/api/assets/{removed['id']}")

    assert names(client) == ["voice", "100%_done", "c-project", "a-project", "b-global"]
    assert names(client, order_by="name") == [
        "100%_done",
        "a-project",
        "b-global",
        "c-project",
        "voice",
    ]
    assert names(client, scope="global") == ["b-global"]
    assert names(client, scope="project", project_id=project["id"]) == [
        "c-project",
        "a-project",
    ]
    assert names(client, character_id=character["id"]) == ["voice"]
    assert names(client, kind="text") == ["c-project"]
    assert names(client, tag="x") == ["a-project", "b-global"]
    assert names(client, tag=["x", "y"]) == ["a-project"]
    assert names(client, group_id=group["id"]) == ["100%_done"]
    assert names(client, q="PROJECT") == ["c-project", "a-project"]
    assert names(client, q="%") == ["100%_done"]
    assert names(client, q="_") == ["100%_done"]

    for order in ("created_at desc", "created_at", "name", "name desc"):
        whole = names(client, order_by=order)
        seen: list[str] = []
        token = None
        while True:
            params = {"order_by": order, "page_size": 2}
            page = client.get(
                "/api/assets", params=params | ({"page_token": token} if token else {})
            ).json()
            seen += [item["name"] for item in page["items"]]
            token = page["next_page_token"]
            if token is None:
                break
        assert seen == whole
    assert client.get("/api/assets", params={"page_token": "x"}).status_code == 422
    assert client.get("/api/assets", params={"page_size": 0}).status_code == 422

    # The assets of a removed project are out of reach and return with it.
    client.delete(f"/api/projects/{project['id']}")
    assert names(client, project_id=project["id"]) == []
    assert "a-project" not in names(client)
    client.post(f"/api/projects/{project['id']}/restore")
    assert names(client, project_id=project["id"]) == ["c-project", "a-project"]

    tags = client.get("/api/tags").json()["items"]
    assert tags == [{"name": "x", "asset_count": 2}, {"name": "y", "asset_count": 1}]
    assert client.get("/api/tags", params={"q": "y"}).json()["items"] == tags[1:]


def test_each_edit_of_an_asset_is_undone_and_redone(client: Client) -> None:
    project = create(client, "/api/projects", name="P")
    character = create(client, "/api/characters", name="Mira")
    group = create(client, "/api/groups", name="G")
    licence = create(client, "/api/licences", spdx_id="CC-BY-4.0")
    asset = add(client, "a")
    second = add(client, "b", tags=["old"])
    address = f"/api/assets/{asset['id']}"

    def state() -> Any:
        return [
            client.get(address).json(),
            client.get(f"/api/assets/{second['id']}").json(),
            client.get("/api/tags").json(),
            client.get("/api/groups").json(),
        ]

    both = [asset["id"], second["id"]]
    edits = [
        lambda: client.patch(address, json={"name": "renamed", "description": "d"}),
        lambda: client.patch(
            address, json={"source": "a studio", "licence_id": licence["id"]}
        ),
        lambda: client.patch(address, json={"protected": True, "tags": ["t1", "t2"]}),
        lambda: client.patch(address, json={"group_ids": [group["id"]]}),
        lambda: client.patch(
            address, json={"scope": "character", "character_id": character["id"]}
        ),
        lambda: client.patch(address, json={"scope": "global"}),
        lambda: client.patch(
            "/api/assets",
            json={
                "ids": both,
                "source": "one source",
                "licence_id": licence["id"],
                "add_tags": ["new"],
                "remove_tags": ["old", "t1"],
                "add_group_ids": [group["id"]],
            },
        ),
        lambda: client.patch("/api/assets", json={"ids": both, "protected": True}),
        lambda: client.post("/api/assets/delete", json={"ids": both}),
        lambda: client.post(f"{address}/restore"),
        lambda: client.delete(address),
    ]
    for edit in edits:
        before = state()
        answer = edit()
        assert answer.status_code < 300, answer.text
        after = state()
        assert after != before
        assert undo(client)["skipped"] == []
        assert state() == before
        assert redo(client)["skipped"] == []
        assert state() == after

    # An edit of an asset of a project is on the line of that project.
    inside = add(client, "inside", **in_project(project))
    client.patch(f"/api/assets/{inside['id']}", json={"name": "inside 2"})
    assert undo(client, project["id"])["operation"] == "update_asset"
    assert client.get(f"/api/assets/{inside['id']}").json()["name"] == "inside"
    outside = client.get("/api/undo-state").json()["undo"]
    assert outside["operation"] == "delete_asset"

    refused = client.patch(address, json={"name": "x"})
    assert (refused.status_code, refused.json()["code"]) == (409, "asset_removed")
    assert client.post(f"/api/assets/{inside['id']}/restore").json()["code"] == (
        "asset_not_removed"
    )


def test_value_changed_since_is_left_and_named(client: Client) -> None:
    project = create(client, "/api/projects", name="P")
    group = create(client, "/api/groups", name="G")
    asset = add(client, "a", **in_project(project))
    address = f"/api/assets/{asset['id']}"
    client.patch(address, json={"name": "b", "group_ids": [group["id"]]})
    # The other line takes the asset out of the group.
    client.delete(f"/api/groups/{group['id']}")
    assert client.get(address).json()["group_ids"] == []

    applied = undo(client, project["id"])
    assert applied["undone"] is True
    assert applied["skipped"] == [
        {"resource": "assets", "id": asset["id"], "member": "group_ids"}
    ]
    assert client.get(address).json()["name"] == "a"


def test_licence_is_recorded_changed_and_shown_with_the_asset(client: Client) -> None:
    assert client.post("/api/licences", json={}).status_code == 422
    licence = create(
        client, "/api/licences", spdx_id="CC-BY-4.0", attribution="required"
    )
    own = create(client, "/api/licences", name="Studio terms")
    assert (licence["entered_by"], licence["commercial_use"]) == ("creator", "unknown")
    listed = client.get("/api/licences").json()["items"]
    assert [item["id"] for item in listed] == [licence["id"], own["id"]]
    assert client.get("/api/licences", params={"q": "studio"}).json()["items"] == [own]

    asset = add(client, "a", licence_id=licence["id"], source="a library")
    assert asset["licence"] == licence
    changed = client.patch(
        f"/api/licences/{licence['id']}", json={"commercial_use": "allowed"}
    )
    assert changed.json()["commercial_use"] == "allowed"
    assert (
        client.get(f"/api/assets/{asset['id']}").json()["licence"]["commercial_use"]
        == "allowed"
    )
    undo(client)
    assert client.get("/api/licences").json()["items"][0]["commercial_use"] == (
        "unknown"
    )
    unnamed = client.patch(f"/api/licences/{own['id']}", json={"name": None})
    assert unnamed.status_code == 422

    with Work(store_of(client)) as work, work.change("test") as change:
        declared = tables.Licence(spdx_id="MIT", entered_by="module")
        change.session.add(declared)
        change.session.flush()
        module_licence = declared.id
    refused = client.patch(f"/api/licences/{module_licence}", json={"name": "x"})
    assert (refused.status_code, refused.json()["code"]) == (
        409,
        "licence_not_editable",
    )


def test_failed_record_puts_the_upload_back(
    client: Client, data_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*args: Any) -> None:
        raise RuntimeError("stopped before the record was written")

    sent = upload(client, SOUND)
    body = {
        "name": "a",
        "kind": "audio",
        "scope": "global",
        "upload": {"id": sent["id"], "file_name": "a.wav"},
        "tags": ["t"],
    }
    with monkeypatch.context() as patched:
        patched.setattr(asset_operations, "set_tags", fail)
        with pytest.raises(RuntimeError):
            client.post("/api/assets", json=body)
    assert names(client) == []
    assert [path.name for path in (data_folder / "uploads").iterdir()] == [sent["id"]]
    assert [
        path for path in (data_folder / "assets").rglob("*") if path.is_file()
    ] == []
    # The same upload makes the asset once the cause is gone.
    assert create(client, "/api/assets", **body)["sha256"] == sent["sha256"]


def test_start_clears_what_an_interruption_left(
    app: FastAPI, data_folder: Path
) -> None:
    with TestClient(app, base_url="http://127.0.0.1") as client:
        kept = add(client, "kept")
        lost = add(client, "lost")
        made = add(client, "made")
        source = add(client, "source")
        link(client, made, source)
        left = upload(client, b"never taken")
        # A file that reached its place when the backend stopped before the
        # record was written.
        stray = data_folder / "assets" / "2026-12" / f"{uuid7()}.wav"
        stray.write_bytes(b"no record")
        (data_folder / location(lost)).unlink()
        # A deletion for good whose records were committed when the backend
        # stopped before the files were deleted.
        with Work(store_of(client)) as work, work.change("test") as change:
            at = datetime.now(UTC)
            change.session.execute(
                update(tables.Asset)
                .where(tables.Asset.id == UUID(source["id"]))
                .values(removed_at=at, purged_at=at)
            )
    assert (data_folder / "uploads" / left["id"]).exists()
    assert (data_folder / location(source)).exists()

    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert list((data_folder / "uploads").iterdir()) == []
        assert not stray.exists()
        assert (data_folder / "unclaimed" / stray.name).read_bytes() == b"no record"
        assert not (data_folder / location(source)).exists()
        assert (data_folder / location(kept)).exists()
        # A record whose file is missing is kept and says so.
        assert client.get(f"/api/assets/{lost['id']}").json()["missing"] is True
        missing = client.get(f"/api/assets/{lost['id']}/content")
        assert (missing.status_code, missing.json()["code"]) == (
            404,
            "asset_content_missing",
        )
        assert client.get(f"/api/assets/{kept['id']}").json()["missing"] is False
        assert client.get(f"/api/assets/{source['id']}/content").status_code == 404


def test_deleting_for_good_follows_what_refers_to_what(
    client: Client, data_folder: Path
) -> None:
    project = create(client, "/api/projects", name="P")
    other = create(client, "/api/projects", name="Q")
    used = add(client, "used", **in_project(project), tags=["t"])
    unused = add(client, "unused", **in_project(project))
    used_but_removed = add(client, "used but removed", **in_project(project))
    made = add(client, "made", **in_project(other))
    link(client, made, used)
    link(client, made, used_but_removed)
    client.patch(f"/api/assets/{unused['id']}", json={"name": "unused 2"})
    client.delete(f"/api/assets/{used_but_removed['id']}")

    in_use = client.post(
        "/api/removed-items/purge",
        json={"items": [{"resource": "projects", "id": project["id"]}]},
    )
    assert (in_use.status_code, in_use.json()["code"]) == (409, "item_not_removed")
    unknown = client.post(
        "/api/removed-items/purge",
        json={"items": [{"resource": "assets", "id": str(uuid7())}]},
    )
    assert (unknown.status_code, unknown.json()["code"]) == (404, "asset_not_found")

    client.delete(f"/api/projects/{project['id']}")
    listed = client.get("/api/removed-items").json()
    # The asset removed before its project is part of the project's row.
    assert [(item["resource"], item["size"]) for item in listed["items"]] == [
        ("projects", 3 * len(SOUND))
    ]
    assert listed["total_size"] == 3 * len(SOUND)

    purged = client.post(
        "/api/removed-items/purge",
        json={"items": [{"resource": "projects", "id": project["id"]}]},
    )
    assert purged.status_code == 200, purged.text
    assert [asset["id"] for asset in purged.json()["kept_as_global"]] == [used["id"]]

    assert client.get(f"/api/projects/{project['id']}").status_code == 404
    kept = client.get(f"/api/assets/{used['id']}").json()
    assert (kept["scope"], kept["project_id"], kept["tags"]) == ("global", None, ["t"])
    assert (data_folder / location(used)).exists()
    assert client.get(f"/api/assets/{unused['id']}").status_code == 404
    assert not (data_folder / location(unused)).exists()
    assert not (data_folder / location(used_but_removed)).exists()

    sources = client.get(f"/api/assets/{made['id']}/sources").json()["items"]
    assert sorted((item["asset"]["name"], item["purged"]) for item in sources) == [
        ("used", False),
        ("used but removed", True),
    ]
    uses = client.get(f"/api/assets/{used['id']}/uses").json()["items"]
    assert [(use["project"]["name"], use["as"]) for use in uses] == [("Q", "source")]
    # The record kept for the list of sources is in no other list.
    assert "used but removed" not in names(client)
    assert client.get("/api/removed-items").json()["items"] == []
    restore = client.post(f"/api/assets/{used_but_removed['id']}/restore")
    assert restore.status_code == 404
    # Nothing of the deleted project is left to undo.
    assert client.get("/api/undo-state").json() == {"undo": None, "redo": None}
    assert (
        client.get("/api/actions", params={"project_id": project["id"]}).json()["items"]
        == []
    )

    # The kept record goes with the last asset made from it.
    client.delete(f"/api/assets/{made['id']}")
    client.post("/api/removed-items/purge", json={"all": True})
    assert client.get(f"/api/assets/{used_but_removed['id']}").status_code == 404
    assert client.get(f"/api/assets/{used['id']}").status_code == 200
    with Work(store_of(client)) as work:
        left = work.session.scalars(select(tables.Asset.name)).all()
        assert left == ["used"]
        origins = work.session.scalars(
            select(tables.Action.origin).where(
                tables.Action.operation == "purge_removed_items"
            )
        ).all()
        assert origins == ["screen", "screen"]


def test_deleted_content_leaves_what_undo_holds(client: Client) -> None:
    asset = add(client, "a")
    stays = add(client, "b")
    client.patch(f"/api/assets/{asset['id']}", json={"name": "a2"})
    client.patch("/api/assets", json={"ids": [asset["id"], stays["id"]], "source": "s"})
    client.delete(f"/api/assets/{asset['id']}")
    client.post("/api/removed-items/purge", json={"all": True})

    # The step that changed both is left with the asset that stays.
    applied = undo(client)
    assert applied["operation"] == "update_assets"
    assert applied["skipped"] == []
    assert client.get(f"/api/assets/{stays['id']}").json()["source"] is None
    assert client.get("/api/undo-state").json()["undo"] is None
    with Work(store_of(client)) as work:
        held = work.session.scalars(
            select(tables.Action.changes).where(tables.Action.changes.is_not(None))
        ).all()
        assert asset["id"] not in str(held)


def test_files_that_cannot_be_deleted_are_cleared_at_the_next_start(
    app: FastAPI, data_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(path: Path) -> None:
        raise OSError("in use by another program")

    with TestClient(app, base_url="http://127.0.0.1") as client:
        asset = add(client, "a")
        client.delete(f"/api/assets/{asset['id']}")
        with monkeypatch.context() as patched:
            patched.setattr(files, "delete", fail)
            purged = client.post("/api/removed-items/purge", json={"all": True})
        assert purged.status_code == 200
        assert client.get(f"/api/assets/{asset['id']}").status_code == 404
        assert (data_folder / location(asset)).exists()
    with TestClient(app, base_url="http://127.0.0.1"):
        assert not (data_folder / location(asset)).exists()
        assert len(list((data_folder / "unclaimed").iterdir())) == 1


def test_period_ends_removed_content_and_old_leftovers(
    client: Client, data_folder: Path
) -> None:
    store = store_of(client)
    old = add(client, "old")
    recent = add(client, "recent")
    in_use = add(client, "in use")
    for asset in (old, recent):
        client.delete(f"/api/assets/{asset['id']}")
    long_ago = datetime.now(UTC) - timedelta(days=31)
    with Work(store) as work, work.change("test") as change:
        change.session.execute(
            update(tables.Asset)
            .where(tables.Asset.id == UUID(old["id"]))
            .values(removed_at=long_ago)
        )
    taken_late = upload(client, b"x")
    fresh = upload(client, b"y")
    aside_old = data_folder / "unclaimed" / "old.wav"
    aside_new = data_folder / "unclaimed" / "new.wav"
    for path in (aside_old, aside_new):
        path.write_bytes(b"z")
    two_days = time.time() - 2 * 86400
    os.utime(data_folder / "uploads" / taken_late["id"], (two_days, two_days))
    os.utime(aside_old, (time.time() - 31 * 86400,) * 2)

    client.patch("/api/settings", json={"removal_period_days": None})
    run_checks(store)
    # With the period switched off, only the upload nobody took goes.
    assert client.get(f"/api/assets/{old['id']}").status_code == 200
    assert not (data_folder / "uploads" / taken_late["id"]).exists()
    assert (data_folder / "uploads" / fresh["id"]).exists()
    assert aside_old.exists()
    gone = client.post(
        "/api/assets",
        json={
            "name": "x",
            "kind": "other",
            "scope": "global",
            "upload": {"id": taken_late["id"], "file_name": "x"},
        },
    )
    assert gone.json()["code"] == "upload_not_found"

    client.patch("/api/settings", json={"removal_period_days": 30})
    run_checks(store)
    assert client.get(f"/api/assets/{old['id']}").status_code == 404
    assert not (data_folder / location(old)).exists()
    assert client.get(f"/api/assets/{recent['id']}").status_code == 200
    assert client.get(f"/api/assets/{in_use['id']}").json()["removed_at"] is None
    assert not aside_old.exists() and aside_new.exists()
    newest = client.get("/api/actions").json()["items"][0]
    assert (newest["operation"], newest["origin"]) == ("purge_removed_items", "backend")
    assert newest["summary"]["items"] == [{"id": old["id"], "name": "old"}]

    # A file with no extension keeps none.
    plain = create(
        client,
        "/api/assets",
        name="notes",
        kind="other",
        scope="global",
        upload={"id": fresh["id"], "file_name": "README"},
    )
    assert plain["extension"] == ""
    assert (data_folder / location(plain)).read_bytes() == b"y"
